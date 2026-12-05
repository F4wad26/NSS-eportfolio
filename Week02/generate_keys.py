# generate_keys.py
# Creates an RSA key pair. Run this once before the sender and receiver.
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

# Generate a 2048-bit private key (65537 is the standard public exponent)
private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

# Save the private key - this one stays secret with the receiver
with open("private_key.pem", "wb") as f:
    f.write(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
    )

# Save the public key - this one can be shared with anyone
public_key = private_key.public_key()
with open("public_key.pem", "wb") as f:
    f.write(
        public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )

print("Keys saved: private_key.pem, public_key.pem")
