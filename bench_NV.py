import argparse
import csv
import os
from pathlib import Path
from time import perf_counter_ns

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, mldsa, mlkem, padding, rsa
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, AESGCMSIV, ChaCha20Poly1305

# oaep settings from practical 8: rsa, dsa, and ecc
OAEP = padding.OAEP(
    mgf=padding.MGF1(hashes.SHA256()),
    algorithm=hashes.SHA256(),
    label=None,
)


def measure(writer, part, algorithm, name, operation, *args, runs=101, message_bytes=0):
    times = []

    # run 0 is the warm-up
    for _ in range(runs):
        start = perf_counter_ns()
        result = operation(*args)
        end = perf_counter_ns()
        times.append(end - start)
        del result

    # write the rows after timing all the runs
    for run, nanoseconds in enumerate(times):
        writer.writerow([part, algorithm, name, message_bytes, run, nanoseconds])


def x25519_encapsulate(receiver_public):
    sender_private = X25519PrivateKey.generate()
    shared_secret = sender_private.exchange(receiver_public)
    ciphertext = sender_private.public_key().public_bytes_raw()
    return shared_secret, ciphertext


def x25519_decapsulate(receiver_private, ciphertext):
    sender_public = X25519PublicKey.from_public_bytes(ciphertext)
    return receiver_private.exchange(sender_public)


def benchmark_x25519(writer):
    # prepare one receiver and one ciphertext before timing
    receiver_private = X25519PrivateKey.generate()
    receiver_public = receiver_private.public_key()
    shared_secret, ciphertext = x25519_encapsulate(receiver_public)
    if x25519_decapsulate(receiver_private, ciphertext) != shared_secret:
        raise ValueError("X25519 shared secrets do not match")

    measure(writer, "kem", "X25519", "keygen", X25519PrivateKey.generate)
    measure(writer, "kem", "X25519", "encapsulate", x25519_encapsulate, receiver_public)
    measure(writer, "kem", "X25519", "decapsulate", x25519_decapsulate, receiver_private, ciphertext)


# alice and bob naming from practical 6: diffie–hellman
# ecdh exchange adapted from practical 8: rsa, dsa, and ecc (section 3.1)
def ecdh_encapsulate(bob_public_key):
    alice_private_key = ec.generate_private_key(bob_public_key.curve)
    shared_key = alice_private_key.exchange(ec.ECDH(), bob_public_key)
    encapsulation = alice_private_key.public_key().public_bytes(
        serialization.Encoding.X962,
        serialization.PublicFormat.UncompressedPoint,
    )
    return shared_key, encapsulation


def ecdh_decapsulate(bob_private_key, encapsulation):
    alice_public_key = ec.EllipticCurvePublicKey.from_encoded_point(
        bob_private_key.curve, encapsulation
    )
    return bob_private_key.exchange(ec.ECDH(), alice_public_key)


def benchmark_ecdh(writer, name, curve):
    bob_private_key = ec.generate_private_key(curve)
    bob_public_key = bob_private_key.public_key()
    secret, encapsulation = ecdh_encapsulate(bob_public_key)
    if ecdh_decapsulate(bob_private_key, encapsulation) != secret:
        raise ValueError(f"{name} shared secrets do not match")

    measure(writer, "kem", name, "keygen", ec.generate_private_key, curve)
    measure(writer, "kem", name, "encapsulate", ecdh_encapsulate, bob_public_key)
    measure(writer, "kem", name, "decapsulate", ecdh_decapsulate, bob_private_key, encapsulation)


def rsa_keygen(key_size):
    return rsa.generate_private_key(public_exponent=65537, key_size=key_size)


# adapted from practical 8: rsa, dsa, and ecc (rsa_hybrid_encrypt_decrypt.py)
def rsa_encapsulate(public_key):
    secret = os.urandom(32)
    return secret, public_key.encrypt(secret, OAEP)


def rsa_decapsulate(private_key, encapsulation):
    return private_key.decrypt(encapsulation, OAEP)


def benchmark_rsa_oaep(writer, key_size):
    name = f"RSA-OAEP-{key_size}"
    private_key = rsa_keygen(key_size)
    public_key = private_key.public_key()
    secret, encapsulation = rsa_encapsulate(public_key)
    if rsa_decapsulate(private_key, encapsulation) != secret:
        raise ValueError(f"{name} shared secrets do not match")

    # rsa key generation has 21 runs, including the warm-up
    measure(writer, "kem", name, "keygen", rsa_keygen, key_size, runs=21)
    measure(writer, "kem", name, "encapsulate", rsa_encapsulate, public_key)
    measure(writer, "kem", name, "decapsulate", rsa_decapsulate, private_key, encapsulation)


# adapted from practical 11: post-quantum cryptography (ml_kem.py)
def benchmark_ml_kem(writer, name, generate_key):
    # use one key pair and one test ciphertext for decapsulation
    bob_private_key = generate_key()
    bob_public_key = bob_private_key.public_key()
    alice_shared_key, ciphertext = bob_public_key.encapsulate()
    bob_shared_key = bob_private_key.decapsulate(ciphertext)
    if bob_shared_key != alice_shared_key:
        raise ValueError(f"{name} shared secrets do not match")

    measure(writer, "kem", name, "keygen", generate_key)
    measure(writer, "kem", name, "encapsulate", bob_public_key.encapsulate)
    measure(writer, "kem", name, "decapsulate", bob_private_key.decapsulate, ciphertext)


# adapted from practical 8: rsa, dsa, and ecc (rsa_sign_verify.py)
def benchmark_rsa_pss(writer, key_size, message):
    name = f"RSA-PSS-{key_size}"
    private_key = rsa_keygen(key_size)
    public_key = private_key.public_key()
    sha256 = hashes.SHA256()
    pss = padding.PSS(mgf=padding.MGF1(sha256), salt_length=padding.PSS.DIGEST_LENGTH)

    # prepare one signature for all verify runs
    signature = private_key.sign(message, pss, sha256)
    public_key.verify(signature, message, pss, sha256)

    measure(writer, "signature", name, "keygen", rsa_keygen, key_size, runs=21)
    measure(writer, "signature", name, "sign", private_key.sign, message, pss, sha256)
    measure(writer, "signature", name, "verify", public_key.verify, signature, message, pss, sha256)


# adapted from practical 8: rsa, dsa, and ecc (ecc_sign_verify.py)
def benchmark_ecdsa(writer, name, curve, hash_algorithm, message):
    private_key = ec.generate_private_key(curve)
    public_key = private_key.public_key()
    ecdsa = ec.ECDSA(hash_algorithm)

    # prepare one signature for all verify runs
    signature = private_key.sign(message, ecdsa)
    public_key.verify(signature, message, ecdsa)

    measure(writer, "signature", name, "keygen", ec.generate_private_key, curve)
    measure(writer, "signature", name, "sign", private_key.sign, message, ecdsa)
    measure(writer, "signature", name, "verify", public_key.verify, signature, message, ecdsa)


# adapted from practical 11: post-quantum cryptography (ml_dsa_sign_verify.py)
def benchmark_direct_signature(writer, name, generate_key, message):
    private_key = generate_key()
    public_key = private_key.public_key()

    # ed25519 and ml-dsa take the message directly
    signature = private_key.sign(message)
    public_key.verify(signature, message)

    measure(writer, "signature", name, "keygen", generate_key)
    measure(writer, "signature", name, "sign", private_key.sign, message)
    measure(writer, "signature", name, "verify", public_key.verify, signature, message)


# adapted from practical 10: authenticated encryption
# examples: aes_gcm_encrypt_decrypt.py, chacha20_poly1305_encrypt_decrypt.py,
# and aes_gcm_siv_encrypt_decrypt.py
def benchmark_aead(writer, name, cipher_class, key_size, message_bytes):
    key_bytes = os.urandom(key_size)
    cipher = cipher_class(key_bytes)
    plaintext_bytes = os.urandom(message_bytes)
    encrypt = cipher.encrypt
    decrypt = cipher.decrypt

    # prepare one ciphertext and nonce for all decrypt runs
    decrypt_nonce = os.urandom(12)
    ciphertext_bytes = encrypt(decrypt_nonce, plaintext_bytes, None)
    if decrypt(decrypt_nonce, ciphertext_bytes, None) != plaintext_bytes:
        raise ValueError(f"{name} decryption did not recover the message")

    times = []
    for _ in range(101):
        # make a fresh nonce before starting the timer
        nonce_bytes = os.urandom(12)
        start = perf_counter_ns()
        result = encrypt(nonce_bytes, plaintext_bytes, None)
        end = perf_counter_ns()
        times.append(end - start)
        del result

    for run, nanoseconds in enumerate(times):
        writer.writerow(["aead", name, "encrypt", message_bytes, run, nanoseconds])

    measure(
        writer, "aead", name, "decrypt", decrypt, decrypt_nonce, ciphertext_bytes, None,
        message_bytes=message_bytes,
    )


def main():
    parser = argparse.ArgumentParser(description="Run the CryptoBench measurements.")
    parser.add_argument("output_dir", type=Path, help="directory for raw.csv")
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.output_dir / "raw.csv"

    try:
        with csv_path.open("x", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["part", "algorithm", "operation", "message_bytes", "run", "nanoseconds"])
            benchmark_rsa_oaep(writer, 3072)
            benchmark_rsa_oaep(writer, 7680)
            benchmark_ecdh(writer, "ECDH-P-256", ec.SECP256R1())
            benchmark_ecdh(writer, "ECDH-P-384", ec.SECP384R1())
            benchmark_ecdh(writer, "ECDH-P-521", ec.SECP521R1())
            benchmark_x25519(writer)
            benchmark_ml_kem(writer, "ML-KEM-768", mlkem.MLKEM768PrivateKey.generate)
            benchmark_ml_kem(writer, "ML-KEM-1024", mlkem.MLKEM1024PrivateKey.generate)

            # all signature algorithms use the same message
            message = os.urandom(1024)
            benchmark_rsa_pss(writer, 3072, message)
            benchmark_rsa_pss(writer, 7680, message)
            benchmark_ecdsa(writer, "ECDSA-P-256", ec.SECP256R1(), hashes.SHA256(), message)
            benchmark_ecdsa(writer, "ECDSA-P-384", ec.SECP384R1(), hashes.SHA384(), message)
            benchmark_ecdsa(writer, "ECDSA-P-521", ec.SECP521R1(), hashes.SHA512(), message)
            benchmark_direct_signature(writer, "Ed25519", ed25519.Ed25519PrivateKey.generate, message)
            benchmark_direct_signature(writer, "ML-DSA-44", mldsa.MLDSA44PrivateKey.generate, message)
            benchmark_direct_signature(writer, "ML-DSA-65", mldsa.MLDSA65PrivateKey.generate, message)
            benchmark_direct_signature(writer, "ML-DSA-87", mldsa.MLDSA87PrivateKey.generate, message)

            for message_bytes in (64, 1024, 16384, 1048576):
                benchmark_aead(writer, "AES-128-GCM", AESGCM, 16, message_bytes)
                benchmark_aead(writer, "AES-256-GCM", AESGCM, 32, message_bytes)
                benchmark_aead(writer, "ChaCha20-Poly1305", ChaCha20Poly1305, 32, message_bytes)
                benchmark_aead(writer, "AES-256-GCM-SIV", AESGCMSIV, 32, message_bytes)
    except FileExistsError:
        parser.exit(1, f"{csv_path} already exists. Choose a new output directory.\n")

    print(f"Created {csv_path}")


if __name__ == "__main__":
    main()
