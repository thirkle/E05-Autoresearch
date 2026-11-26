# Running the project unattended, from a separate Windows user

For a month away: the runner runs as its own standard Windows user
(`tasrunner`), so its agents can't read your profile, browser or sign-ins.
You control it from the Claude app on your phone through a Claude Code
Remote Control session that starts whenever that user signs in.

Everything moves to `C:\TAS`:

| Folder | What |
|---|---|
| `C:\TAS\TMN_TAS\Autoresearch` | the project (with its git history) |
| `C:\TAS\TMN_TAS\Autoresearch_private`, `C:\TAS\TMN_TAS\*.Gbx` | private reference data and replays (agents may not read them) |
| `C:\TAS\ForeverTAS_Custom` | ForeverTAS: the app, `ftas.py`, the source agents may read |
| `C:\TAS\E05 export` | the E05 team's material (open to agents) |

Your own copies stay where they are and are not changed. After the move,
work in `C:\TAS\TMN_TAS\Autoresearch` only, or the two copies drift apart.

## 1. As yourself, elevated (once)

Stop the runner and close ForeverTAS, then in PowerShell **as administrator**:

```powershell
cd ~\Downloads\TMN_TAS\Autoresearch
powershell -ExecutionPolicy Bypass -File setup\1-admin-prepare.ps1
```

It asks for a password for `tasrunner` (keep it: automatic sign-in needs it).
It also:
- installs Python 3.10 and 3.12 for all users with winget (it asks you to accept their terms);
- copies everything to `C:\TAS` and rewrites the paths written into the project (`harness/relocate.py`);
- gives `C:\TAS` to `tasrunner`, keeping full access for you;
- stages your Kaggle token for `tasrunner`;
- turns off sleep and hibernation on mains power.

## 2. As tasrunner (once)

Sign in to Windows as `tasrunner` (Start menu → your picture → Switch user),
then in an ordinary PowerShell:

```powershell
cd C:\TAS\TMN_TAS\Autoresearch
powershell -ExecutionPolicy Bypass -File setup\2-user-setup.ps1
```

It installs numpy, the Kaggle CLI and the standalone Claude Code CLI into
this profile, and points ForeverTAS at the game's Packs. A browser then opens
three times for Claude sign-ins:

| Sign-in | Account | Used for |
|---|---|---|
| `alt` | account-2@example.com | the runner's sessions (default, `runner.json` `claude_account`) |
| `main` | account-1@example.com | the runner with `--account main` |
| the CLI's own sign-in | your choice | the phone-control session |

It registers the scheduled task "TAS autoresearch" and ends with checks: ForeverTAS answers, and a runner dry run prints the account.

Then run `setup\start-tas.ps1` once by hand and answer any first-run questions
(trusting the folder, Remote Control) so later starts need nothing. Open the
Claude app on your phone: the session "TAS runner" is listed under Claude
Code. Try "how did the last run go?".

## 3. Windows settings (as yourself, once)

- **Automatic sign-in as tasrunner** after a restart: Sysinternals
  **Autologon** (from Microsoft; stores the password encrypted) or
  `netplwiz`.
  - In `netplwiz`, untick "Users must enter a user name and password",
    then pick `tasrunner`.
  - If that box is missing, turn off Settings → Accounts → Sign-in options →
    "Require Windows Hello sign-in".
- **Windows Update:** Settings → Update & Security → Pause updates (up to
  35 days) just before you leave, and set active hours to the whole day.
- **BIOS:** "Restore on AC power loss" = Power On, so a power cut ends in a restart.
- **Your own account:** sign out before you leave (or lock it). If you stay
  signed in alongside tasrunner, both sessions run. tasrunner's ForeverTAS
  windows are graphics apps, so check once that searches still run while
  its session is in the background (switch user and back).

## Day to day, from your phone

In the "TAS runner" session in the Claude app:

- "Start an 8-hour run": `py -3.10 -I runner.py --hours 8`.
  - Add `--account main` to use account-1's limit instead of account-2's.
  - Each account keeps its own usage log, `state/usage-<name>.tsv`.
- "How did the run go?": `reports/`, `current_best/`, `priorities.md`.
- Anything you'd ask here: change the focus, add feedback, and so on.

The runner's first log line names the account it uses. It refuses to start
if that account isn't signed in. To sign an account in again:

```powershell
powershell -ExecutionPolicy Bypass -File setup\sign-in-account.ps1 alt
```

## Before you leave

Do a trial run of a night or two as `tasrunner`, driven from your phone.
Also restart the PC once on purpose, to check that it signs in, the
session comes back, and a run can be started.
