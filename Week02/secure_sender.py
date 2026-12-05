# secure_sender.py
# Improved sender. Usage:
#   python3 secure_sender.py "your message here"
#   python3 secure_sender.py "your message" --tamper   (flips one byte to test detection)
import socket
import struct
import sys
import os
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

message = (sys.argv[1] if len(sys.argv) > 1 else "Hello from the secure sender!").encode()
tamper = "--tamper" in sys.argv

with open("public_key.pem", "rb") as f:
    public_key = serialization.load_pem_public_key(f.read())

aes_key = AESGCM.generate_key(bit_length=256)
nonce = os.urandom(12)  # GCM uses a 12-byte nonce; never reuse one with the same key
ciphertext = AESGCM(aes_key).encrypt(nonce, message, None)

encrypted_key = public_key.encrypt(
    aes_key,
    padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                 algorithm=hashes.SHA256(), label=None))

if tamper:
    ciphertext = bytes([ciphertext[0] ^ 1]) + ciphertext[1:]
    print("Tampering: flipped one bit of the ciphertext")


def part(b):
    return struct.pack("!I", len(b)) + b


with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect(("localhost", 65433))
    s.sendall(part(encrypted_key) + part(nonce) + part(ciphertext))

print("Sent", len(message), "byte message, encrypted.")
