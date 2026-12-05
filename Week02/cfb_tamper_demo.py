# cfb_tamper_demo.py
# Shows that the lab's AES-CFB mode keeps the message secret but doesn't
# protect it from being changed. An attacker who guesses part of the message
# can edit it without knowing the key.
import os
import warnings
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

warnings.filterwarnings("ignore")  # CFB is marked as outdated in newer versions

key, iv = os.urandom(32), os.urandom(16)
message = b"TRANSFER TO ALICE: GBP 0100"

enc = Cipher(algorithms.AES(key), modes.CFB(iv)).encryptor()
ciphertext = bytearray(enc.update(message) + enc.finalize())

# Attacker doesn't know the key, but guesses the message format.
# XOR-ing the ciphertext changes the decrypted text in the same position.
# (Changing a byte also scrambles the NEXT 16-byte block, so the attacker
#  targets the amount at the end of the message where nothing follows it.)
original, wanted = b"0100", b"9900"
for i in range(4):
    ciphertext[23 + i] ^= original[i] ^ wanted[i]

dec = Cipher(algorithms.AES(key), modes.CFB(iv)).decryptor()
print("Sent:    ", message.decode())
print("Received:", (dec.update(bytes(ciphertext)) + dec.finalize()).decode())
print("The receiver has no way of knowing the message was changed.")
