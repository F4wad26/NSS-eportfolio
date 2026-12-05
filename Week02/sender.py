# sender.py
# Client: encrypts a message and sends it to the receiver.
import socket
import os
import pickle
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# Load the receiver's public key
with open("public_key.pem", "rb") as f:
    public_key = serialization.load_pem_public_key(f.read())

message = b"Hello from the secure sender! This is confidential."

# 1. Make a random AES-256 key and IV for this message
aes_key = os.urandom(32)
iv = os.urandom(16)

# 2. Encrypt the message with AES
cipher = Cipher(algorithms.AES(aes_key), modes.CFB(iv))
encryptor = cipher.encryptor()
encrypted_message = encryptor.update(message) + encryptor.finalize()
print("Encrypted message (hex):", encrypted_message.hex())

# 3. Encrypt the AES key with RSA so only the receiver can unlock it
encrypted_key = public_key.encrypt(
    aes_key,
    padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None
    )
)

# 4. Put it all together and send it
payload = pickle.dumps((encrypted_key, iv, encrypted_message))

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect(("localhost", 65432))
    s.sendall(payload)

print("Encrypted message sent!")
