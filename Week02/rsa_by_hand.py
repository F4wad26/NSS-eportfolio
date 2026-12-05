# rsa_by_hand.py
# Working through the RSA maths with small numbers so I can see each step.
# (Never use numbers this small for real - it's just to understand how it works.)
from math import gcd

# Step 1: pick two prime numbers
p, q = 61, 53

# Step 2: n is part of both keys
n = p * q

# Step 3: Euler's totient
phi = (p - 1) * (q - 1)

# Step 4: pick e - it must not share any factors with phi
e = 17
assert gcd(e, phi) == 1

# Step 5: d is the number that "undoes" e (modular inverse)
d = pow(e, -1, phi)

print(f"p = {p}, q = {q}")
print(f"n = p * q = {n}")
print(f"phi = (p-1)(q-1) = {phi}")
print(f"Public key  (e, n) = ({e}, {n})")
print(f"Private key (d, n) = ({d}, {n})")
print(f"Check: e * d mod phi = {(e * d) % phi}\n")

# Encrypt and decrypt a number
m = 65
c = pow(m, e, n)
print(f"Message m = {m}")
print(f"Encrypt: c = m^e mod n = {c}")
print(f"Decrypt: m = c^d mod n = {pow(c, d, n)}\n")

# Encrypt a short word letter by letter
word = "HI"
encrypted = [pow(ord(ch), e, n) for ch in word]
decrypted = "".join(chr(pow(c, d, n)) for c in encrypted)
print(f"'{word}' encrypted -> {encrypted}")
print(f"Decrypted back     -> '{decrypted}'\n")

# Why small keys are useless: an attacker who knows n can just factor it
print("Attacker only knows the public key (e, n). Trying to factor n...")
for i in range(2, n):
    if n % i == 0:
        fp, fq = i, n // i
        break
cracked_d = pow(e, -1, (fp - 1) * (fq - 1))
print(f"Found p = {fp}, q = {fq} -> private key d = {cracked_d}")
print("Cracked instantly. Real RSA uses 2048-bit n, which nobody can factor in practice.\n")

# Why 'textbook' RSA is unsafe: same input always gives the same output
print("Textbook RSA has no randomness:")
print(f"  encrypt(65) = {pow(65, e, n)}")
print(f"  encrypt(65) = {pow(65, e, n)}  <- identical, so an attacker can spot repeats")
print("That's why the lab code uses OAEP padding, which adds randomness.")
