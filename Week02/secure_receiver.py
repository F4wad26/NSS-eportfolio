# secure_receiver.py
# My improved version of the receiver.
# Changes from the lab version:
#   - No pickle: pickle.loads() on data from the network can run attacker code
#   - AES-GCM instead of CFB, so any tampering with the message is detected
#   - Each part is sent with its length first, so the receiver knows where it ends
import socket
import struct
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

MAX_PART = 1_000_000  # refuse anything silly-sized


def recv_exact(conn, size):
    data = b""
    while len(data) < size:
        chunk = conn.recv(size - len(data))
        if not chunk:
            raise ConnectionError("connection closed early")
        data += chunk
    return data


def recv_part(conn):
    (length,) = struct.unpack("!I", recv_exact(conn, 4))
    if length > MAX_PART:
        raise ValueError("part too large")
    return recv_exact(conn, length)


with open("private_key.pem", "rb") as f:
    private_key = serialization.load_pem_private_key(f.read(), password=None)

oaep = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(), label=None)

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("localhost", 65433))
    s.listen()
    print("Secure receiver waiting on port 65433...")
    conn, addr = s.accept()
    with conn:
        print(f"Connected by {addr}")
        encrypted_key = recv_part(conn)
        nonce = recv_part(conn)
        ciphertext = recv_part(conn)

try:
    aes_key = private_key.decrypt(encrypted_key, oaep)
    message = AESGCM(aes_key).decrypt(nonce, ciphertext, None)
    print("Decrypted message:", message.decode())
except (InvalidTag, ValueError):
    print("Message rejected: it was tampered with or encrypted with the wrong key.")
