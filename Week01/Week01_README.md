# Week 1 – Foundations of Computer Security and Python Basics

## What this week was about
This week covered the basics of computer security. The main idea was the CIA triad: Confidentiality, Integrity and Availability. We looked at six real cyber attacks and worked out which part of the triad each one hit hardest. We also looked at the difference between passive attacks, where someone just watches or steals data, and active attacks, where someone changes or breaks something.

The second half of the week was Python. I set up VS Code with Jupyter and went through the exercises, which got more security-focused towards the end with a password checker and a Caesar cipher.

## Files in this folder
| File | What's in it |
|------|--------------|
| [`Week01_Python_Fundamentals.ipynb`](Week01_Python_Fundamentals.ipynb) | My answers to all 8 Python exercises, with the output |
| [`Career_Readiness.md`](Career_Readiness.md) | Job research and skills gap analysis (assessment first step) |
| `screenshots/` | Screenshots of my code running |

---

## Part 1 – CIA Triad Case Studies

These are the definitions we used (from NIST):
- **Confidentiality:** only people who are allowed to see information can see it
- **Integrity:** information isn't changed or destroyed by someone who shouldn't be able to
- **Availability:** people can get to the information and systems when they need them

### Quick summary
| Incident | Main impact | Also affected | Attack type |
|----------|-------------|---------------|-------------|
| A. Equifax (2017) | Confidentiality | Availability (systems taken offline) | Active break-in, then passive data theft |
| B. Stuxnet (2010) | Integrity | Availability | Active |
| C. Dyn DDoS (2016) | Availability | Not really | Active |
| D. Colonial Pipeline (2021) | Availability | Confidentiality | Active |
| E. MOVEit (2023) | Confidentiality | Integrity | Active, then passive |
| F. SolarWinds (2020) | Integrity | Confidentiality | Active, then passive |

### A. Equifax – Confidentiality
Attackers got in through a known bug in Apache Struts (CVE-2017-5638). A fix had been out for about two months, but Equifax hadn't installed it. Once inside, the attackers spent weeks taking personal data on about 147 million people: names, dates of birth, Social Security numbers and addresses.

I put this as confidentiality because nothing was really changed or broken. Equifax kept running. The damage was that private data ended up with people who shouldn't have it. You can change a password, but you can't change your date of birth or Social Security number, so the harm lasts.

There was some impact on availability too, because Equifax took systems offline while it investigated. What stood out to me is that this wasn't some advanced hack. It was a missed update.

### B. Stuxnet – Integrity
Stuxnet was a worm that got into Iran's Natanz nuclear site through USB sticks, even though the network wasn't connected to the internet. It changed the code on the Siemens controllers running the centrifuges, so they sped up and slowed down until they broke. While that was happening, it showed the operators normal-looking readings so they didn't notice.

This one is integrity because the attack was all about changing things: the control code and the data the operators were looking at. Nothing important was stolen, and the plant kept running. It just ran wrong. The secondary impact was availability, as around 1,000 centrifuges were destroyed.

The main lesson for me was that being cut off from the internet isn't enough protection if someone can just walk in with a USB stick.

### C. Dyn DDoS – Availability
In October 2016 the Mirai botnet used hundreds of thousands of hacked smart devices, mostly cameras and DVRs still on their default passwords, to flood Dyn's DNS servers with traffic. DNS is what turns a website name into an address, so when Dyn went down, people couldn't reach Twitter, Spotify, Reddit and a lot of other sites for hours.

This is clearly availability. No data was stolen or changed. The whole point was to stop people using the services. It also showed that a lot of big websites were relying on just one DNS provider, which made it a single point of failure.

### D. Colonial Pipeline – Availability
In May 2021 the DarkSide group got into Colonial Pipeline using an old VPN account that didn't have multi-factor authentication. They stole around 100 GB of data, then ran ransomware on the company's IT systems. Colonial shut the pipeline down for about six days, which caused fuel shortages and panic buying on the US East Coast. They paid around $4.4 million in Bitcoin, and the FBI later got about half of it back.

I chose availability because the biggest effect was that fuel couldn't move. Ransomware is basically an availability attack, because it locks you out of your own data. Something I found interesting is that the pipeline controls themselves weren't hit. Colonial shut it down because it couldn't run billing without its IT systems. Confidentiality was also affected, since data was stolen first so it could be used as extra blackmail.

### E. MOVEit – Confidentiality
In 2023 the Cl0p gang found a zero-day SQL injection bug (CVE-2023-34362) in MOVEit Transfer, a file transfer tool used by thousands of organisations. They used it to download huge amounts of data. In the UK, the payroll company Zellis was hit, which meant staff data from the BBC, British Airways and Boots was taken.

This is confidentiality, because Cl0p didn't lock anything this time. They just stole the data and threatened to publish it. There's an integrity side too, because SQL injection let them run their own commands on the database and plant a web shell.

What I took from this is that you can be breached without your own systems being hacked. The BBC got caught up because of a supplier of a supplier.

### F. SolarWinds – Integrity
Hackers linked to Russian intelligence got into SolarWinds' build system and hid a backdoor (called SUNBURST) inside a normal update for their Orion software. The update was properly signed, so about 18,000 customers installed it without suspecting anything. The attackers then picked the most valuable targets, including US government departments, and spied on them for months before it was found in December 2020.

I went with integrity because the whole attack depended on tampering with software people trusted. Code signing showed that the update came from SolarWinds, but not that their build process was clean. You could argue confidentiality is the main one, since spying was the end goal. But without the integrity breach first, none of it would have happened.

### Group discussion points
A lot of these incidents hit more than one part of the triad, and which one you call the "main" one depends on whether you look at how the attack worked or what damage it did. SolarWinds and MOVEit both started by breaking integrity to get in, but the actual goal was stealing data. Ransomware has changed as well. Colonial was locked up and had its data stolen, and by the time of MOVEit, Cl0p had stopped bothering with encryption at all. So I think the CIA triad is more useful as a way of looking at an attack from different angles than as boxes that every attack has to fit into.

---

## Part 2 – Python Exercises

All my code and output is in the [notebook](Week01_Python_Fundamentals.ipynb). A quick rundown:

- **Exercises 1–5:** Maths, data types, if statements, loops and functions. Where the exercises asked for user input, I added checks so the program doesn't crash if someone types something unexpected.
- **Exercise 6, password checker:** It tells you every rule your password fails, not just the first one. In the interactive version I used `getpass` so the password doesn't show on screen.
- **Exercise 7, Caesar cipher:** It works with upper and lower case, wraps round from Z back to A, and leaves spaces and punctuation alone. I also wrote a short brute-force script that tries all 25 keys, to show how easy it is to break.
- **Exercise 8, Hangman:** It picks a random word, ignores letters you've already guessed, and you can give it a list of guesses so it can be tested without typing.

### Screenshots
![VS Code setup](screenshots/vscode_setup.png)
![Password checker](screenshots/password_checker.png)
![Caesar brute force](screenshots/caesar_bruteforce.png)

---

## Problems I ran into
- **Caesar cipher going past Z:** Shifting X by 3 just using `chr(ord(c) + 3)` gave me `[` instead of A. I fixed this by taking away `ord('A')`, using `% 26` to wrap round, then adding it back. For decrypting, I used `-key % 26`, so the same function does both.
- **Spaces and punctuation:** At first these were getting shifted too, which messed up the output. Checking whether each character is a letter first fixed it.
- **input() in Jupyter:** Cells waiting for input stopped the notebook from running all the way through. I turned each exercise into a function, tested it with set values, and put the interactive version behind an `INTERACTIVE` switch.
- **Password messages:** When more than one rule failed, the error message came out as a clunky sentence, so I changed how the rules are joined together.

## Reflection
Before this week, I thought each attack would fit neatly into one part of the CIA triad, but most of the real ones hit two or even all three. What surprised me most was how basic the causes were. Equifax hadn't installed an update, Colonial Pipeline had an old password with no MFA, and Mirai worked because people never changed the default passwords on their cameras. None of that needed clever hacking. From my time working as a security officer, this feels familiar. Most problems happened because someone skipped a basic procedure, not because someone did something sophisticated.

The Python side made some of the theory click. With the password checker, I realised `Pa$$word123` passes every rule but would be one of the first passwords an attacker tries. A checker like this can make people feel safer than they are. That's probably why the NCSC now recommends longer passphrases, like three random words, instead of forcing symbols in. The Caesar cipher was similar. Breaking it took a few lines of code, because there are only 25 possible keys. It showed me why real encryption like AES uses keys so big they can't be guessed. The security has to come from the key, not from keeping the method secret.

**Next time** I'd like to improve the password checker so it checks against a list of leaked passwords, and try breaking a cipher with letter frequency analysis instead of just trying every key.
