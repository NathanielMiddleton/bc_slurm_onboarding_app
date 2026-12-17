---
title: Logging in with SSH keys
section: Getting started
order: 20
minutes: 10
summary: Create a key pair, install it, fix permissions
---

# Logging in with SSH keys

An SSH key is a **pair** of files:

| File | What it is | Share it? |
|---|---|---|
| `id_ed25519` | **private key** – proves who you are | **Never.** Keep it on your own computer. |
| `id_ed25519.pub` | **public key** – the matching lock | Yes. Put it on any server you want to log in to. |

The server keeps a list of public keys that may log in as you in `~/.ssh/authorized_keys` – one key per line.

> [!NOTE]
> Keys are safer than passwords and, with an agent, mean you type your passphrase once per session instead of every login.

---

## Step 1 – make a key on *your own computer*

Run this **on your laptop/desktop**, not on the cluster. It works in macOS Terminal, Linux, and Windows PowerShell.

```bash
ssh-keygen -t ed25519 -C "{{ user }}@my-laptop"
```

- Press [[Enter]] to accept the default location (`~/.ssh/id_ed25519`)
- **Choose a passphrase.** It encrypts the private key if your laptop is lost or stolen.

> [!WARNING]
> If you already have a key there, `ssh-keygen` asks before overwriting. Say **no** unless you're sure – you could lock yourself out of other servers.

---

## Step 2 – put the public key on the cluster

**Easiest (macOS / Linux):**

```bash
ssh-copy-id {{ user }}@{{ login_host }}
```

**Windows PowerShell** (no `ssh-copy-id`):

```bash
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh {{ user }}@{{ login_host }} "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

**Or paste it here** – copy the single line from `id_ed25519.pub` into the box on the next slide.

---

## Step 2 (alternative) – paste your public key

<div data-widget="ssh-keys"></div>

---

## Permissions matter

SSH silently **ignores** your keys if your files are too open. The rules:

```bash
chmod go-w ~                        # home: not writable by others
chmod 700 ~/.ssh                    # only you can enter
chmod 600 ~/.ssh/authorized_keys    # only you can read/write
chmod 600 ~/.ssh/id_ed25519         # private keys: only you
```

Check yours:

```bash run
ls -ld ~ ~/.ssh; ls -l ~/.ssh 2>/dev/null
```

> [!CAUTION]
> Many clusters create a key in `~/.ssh` for you automatically, so that jobs can move between nodes. **Don't delete or replace keys you didn't create** – multi-node jobs may stop working.

---

## Step 3 – make logging in easy

On your own computer, add this to `~/.ssh/config`:

```text
Host cluster
    HostName {{ login_host }}
    User {{ user }}
    IdentityFile ~/.ssh/id_ed25519
    AddKeysToAgent yes
```

Now you can just type:

```bash
ssh cluster
scp results.csv cluster:~/project/
```

Load your key into the **agent** once per session so you only type the passphrase once:

```bash
ssh-add ~/.ssh/id_ed25519
```

---

## When it doesn't work

Run SSH in verbose mode **from your computer** and read the lines about keys:

```bash
ssh -v {{ user }}@{{ login_host }}
```

| You see | Usually means |
|---|---|
| `Offering public key ... ` then `Authentications that can continue` | Key isn't in `authorized_keys`, or permissions are wrong |
| `no such identity` | Wrong `IdentityFile` path |
| `Permission denied (publickey)` and no password prompt | Site only allows keys – install yours via the OOD shell or this app |
| `bad permissions` / `UNPROTECTED PRIVATE KEY FILE` | `chmod 600` your private key |

Still stuck? Contact **{{ support_contact }}** – include the `ssh -v` output, **never** your private key.
