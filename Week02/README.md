# Week 2 – Foundations of Network Security: RSA and Sockets

## What this week was about
This week was about using encryption to send a message safely over a network. We used two kinds of encryption together:

- **RSA** (asymmetric): there's a public key anyone can use to lock something, and a private key that only the receiver has to unlock it. It's secure but slow, and it can only encrypt small amounts of data.
- **AES** (symmetric): the same key locks and unlocks. It's very fast, but both sides need the key, and you can't just send it in the open.

The lab combines them, which is called **hybrid encryption**. The sender makes a random AES key and encrypts the message with it. It then encrypts that AES key with the receiver's RSA public key and sends both. Only the receiver's private key can unlock the AES key, and only the AES key can unlock the message. This is basically how HTTPS/TLS worked for a long time.

```
SENDER                                          RECEIVER
message ──AES key──> encrypted message ──┐
AES key ──RSA public key──> locked key ──┼──socket──> RSA private key unlocks AES key
                                         │            AES key unlocks message
random IV ───────────────────────────────┘
```

The messages are sent with Python's **socket** library: the receiver acts as a server listening on port 65432, and the sender connects to it as a client.

## Files in this folder
| File | What it does |
|------|--------------|
| [`generate_keys.py`](generate_keys.py) | Makes the RSA key pair (run once) |
| [`receiver.py`](receiver.py) | Lab server: receives and decrypts the message |
| [`sender.py`](sender.py) | Lab client: encrypts and sends the message |
| [`rsa_by_hand.py`](rsa_by_hand.py) | My own script working through the RSA maths with small numbers, then cracking it |
| [`cfb_tamper_demo.py`](cfb_tamper_demo.py) | Shows an attacker changing an AES-CFB message without the key |
| [`pickle_danger_demo.py`](pickle_danger_demo.py) | Shows why `pickle.loads()` on network data is dangerous |
| [`secure_sender.py`](secure_sender.py) / [`secure_receiver.py`](secure_receiver.py) | My improved version that fixes those problems |
| `.gitignore` | Stops my private key being uploaded to GitHub |
| [`Peer_Discussion.md`](Peer_Discussion.md) | Group work: career readiness discussion with a partner |

---

## Part 1 – Running the lab

1. Installed the library with `pip3 install cryptography`.
2. Ran `generate_keys.py`, which created `private_key.pem` and `public_key.pem`.
3. Opened two terminal windows. Started `receiver.py` in the first one, which waits for a connection.
4. Ran `sender.py` in the second one. The receiver printed the decrypted message.

[Keys generated] 
<img width="873" height="199" alt="Screenshot 2026-12-06 at 00 08 05" src="https://github.com/user-attachments/assets/4c8a5bc1-2fcc-4831-bc5a-509b94fede77" />


[Receiver and sender running side by side]<img width="462" height="273" alt="Screenshot 2026-12-06 at 00 36 47" src="https://github.com/user-attachments/assets/1bdb53c4-e724-492f-b1a0-329d6774f8c0" />

The sender also prints the encrypted message in hex, so you can see it's unreadable on the way across. The receiver shows the encrypted AES key is 256 bytes, which makes sense because a 2048-bit RSA key produces 2048 / 8 = 256 bytes of output.

---

## Part 2 – Understanding RSA (rsa_by_hand.py)

The `cryptography` library hides all the maths, so I wrote a script to go through it step by step with small numbers:

| Step | Value |
|------|-------|
| Pick two primes | p = 61, q = 53 |
| n = p × q | 3233 |
| φ(n) = (p−1)(q−1) | 3120 |
| Pick e (no common factors with φ) | 17 |
| d = inverse of e mod φ | 2753 |
| Public key / private key | (17, 3233) / (2753, 3233) |

Encrypting 65 gives `65^17 mod 3233 = 2790`, and decrypting gives `2790^2753 mod 3233 = 65` back.

Then I played the attacker. If you only know the public key (17, 3233), you can just try dividing 3233 by every number until you find 53 × 61, and then work out d yourself. With small numbers this takes no time at all. **RSA is only secure because factoring a 2048-bit n is practically impossible**, not because the maths is secret.

The script also shows that "textbook" RSA always gives the same output for the same input (65 → 2790 every time), so an attacker could spot repeated messages. That's why the lab uses **OAEP padding**, which adds randomness so the same message encrypts differently each time.

[RSA by hand output]<img width="536" height="443" alt="Screenshot 2026-12-06 at 00 17 49" src="https://github.com/user-attachments/assets/e8b7e40c-298c-4d14-8b75-3a9db1650760" />


---

## Part 3 – Security problems I found in the lab code

The lab code keeps the message **confidential**, but when I looked at it against the CIA triad from Week 1, I found some gaps.

### 1. No integrity: messages can be changed (cfb_tamper_demo.py)
AES in CFB mode only hides the message. It doesn't check whether it was changed. In my demo, the message `TRANSFER TO ALICE: GBP 0100` is encrypted, and an "attacker" who never sees the key flips some bits in the ciphertext. The receiver decrypts `TRANSFER TO ALICE: GBP 9900` and has no idea anything is wrong. This works because CFB XORs the message with a keystream, so changing a bit in the ciphertext changes the same bit in the decrypted text.

![CFB tamper demo]<img width="460" height="142" alt="Screenshot 2026-12-06 at 00 18 57" src="https://github.com/user-attachments/assets/8712c736-0045-4073-ad79-1b1ccfc2cb1e" />


### 2. pickle can run an attacker's code (pickle_danger_demo.py)
The receiver calls `pickle.loads()` on whatever arrives over the network. Pickle isn't just data: it can tell Python to run functions while loading. My demo builds a payload that runs a shell command the moment it's unpickled. On a real server, anyone who can connect to port 65432 could take over the machine. The Python docs specifically warn never to unpickle data you don't trust.

![Pickle demo]<img width="562" height="157" alt="Screenshot 2026-12-06 at 00 19 49" src="https://github.com/user-attachments/assets/306c3529-54ee-40b4-b751-684c03846767" />


### 3. No authentication
The public key is public, so **anyone** can encrypt a message and send it. The receiver can't tell who sent it. And if an attacker swapped `public_key.pem` for their own key before the sender used it (a man-in-the-middle attack), they could read everything. Real systems fix this with digital signatures and certificates (as in HTTPS).

### 4. The private key isn't protected
`generate_keys.py` saves the private key with `NoEncryption()`, so anyone who gets the file has the key. I added a `.gitignore` so `.pem` files never get uploaded to this public repo. Pushing a private key to GitHub is a common real-world mistake.

---

## Part 4 – My improved version

`secure_sender.py` and `secure_receiver.py` fix problems 1 and 2:

| Lab version | My version | Why |
|-------------|------------|-----|
| AES-CFB | **AES-GCM** | GCM adds an authentication tag, so any change to the message is detected and rejected |
| `pickle` | **Length-prefixed bytes** (`struct`) | Each part is sent as a 4-byte length followed by the data, so there's nothing that can run code |
| Reads until the connection closes | Reads exact lengths, with a size limit | Stops someone sending huge amounts of data to fill up memory |
| Fixed message | Message from the command line | Easier to test |

To test it, I ran the receiver, then the sender normally, and then with `--tamper`, which flips one bit:

```
python3 secure_sender.py "Meet at the library at 3pm"
→ Decrypted message: Meet at the library at 3pm

python3 secure_sender.py "Meet at the library at 3pm" --tamper
→ Message rejected: it was tampered with or encrypted with the wrong key.
```

![Secure version and tamper test]<img width="410" height="225" alt="Screenshot 2026-12-06 at 00 25 29" src="https://github.com/user-attachments/assets/8efc3b87-80f2-468d-a9ac-53b1e91844d3" />


This still doesn't fix authentication (problem 3). That would need the sender to sign messages with their own private key. Something to try later.

---

## Problems I ran into
- **Receiver has to start first:** If the sender runs first, it fails with `ConnectionRefusedError`, because nothing is listening on the port yet.
- **CFB deprecation warning:** The newer version of `cryptography` prints a warning that CFB has been moved to "decrepit" (outdated) ciphers and will be removed. That's a hint from the library developers that you shouldn't use it anymore, which led me to look into GCM.
- **Changing a byte in CFB scrambles the next block:** My first tamper demo crashed with a `UnicodeDecodeError`. Changing a byte also messes up the next 16-byte block. I moved the part being changed to the end of the message so nothing came after it.
- **Port already in use:** If I re-ran the receiver straight away, the port could still be held. I added `SO_REUSEADDR` in my version and used a different port (65433) so both versions could run.
<!-- Add anything else that went wrong when you ran it -->

## Reflection
Before this lab, I thought of encryption as one thing: either something is encrypted or it isn't. Now I can see that encryption alone only covers confidentiality. The lab code hides the message perfectly well, but an attacker could still change it (integrity), pretend to be someone else (authentication), or take over the receiver through pickle. It's the CIA triad from Week 1 again. Getting one part right doesn't mean the system is secure.

Working through RSA by hand made it much clearer why key size matters. With p = 61 and q = 53, I could crack the private key in a loop that took no time at all, so all of RSA's security comes from how hard it is to factor a really big number. It also explained why hybrid encryption is used: RSA is slow and can only encrypt something smaller than the key, so it's used to lock a small AES key, and AES does the heavy lifting.

The biggest lesson for me was that working code isn't the same as secure code. Everything in the lab ran fine, but `pickle.loads()` on network data is a remote code execution hole, and CFB lets messages be silently edited. Small choices like these are where real vulnerabilities come from. The trade-off with my improved version is that it's a bit more complicated, and GCM has its own rule: you must never reuse a nonce with the same key, or the security breaks down.

**Next steps:** Add RSA signatures so the receiver can check who sent the message, and look at how TLS handles all of this, including certificates and forward secrecy.
