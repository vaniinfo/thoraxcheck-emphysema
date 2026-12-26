# Gated dataset access (CT-RATE): setting the Hugging Face token safely

CT-RATE (`ibrahimhamamci/CT-RATE`, licence CC BY-NC-SA 4.0) is gated.
- A download works only after the account owner has accepted the dataset terms on its Hugging Face page and has a **read** token.
- Never bypass the gate, and never download with someone else's token.

## 1. Rules

| Do | Don't |
|---|---|
| Keep the token in the environment variable `HF_TOKEN` for one session, or type it when a `.bat` file asks | put the token in a source file, config, `.env`, notebook, doc, commit message, run manifest or log |
| Use a **read-only** token | use a write token |
| Clear the variable after the download (the `.bat` files do this) | print it (`echo %HF_TOKEN%`, `print(os.environ[...])`) |
| Revoke the token on huggingface.co if it was ever exposed | paste it into a chat or an AI tool |

The project scripts read the token from `HF_TOKEN` only. They pass it to `huggingface_hub` and never print or store it.

## 2. Setting the token for one session

**Easiest:** double-click the `.bat` file (for example `fetch_emphysema_followup.bat`). If `HF_TOKEN` is not set, it asks for the token, uses it, and clears it at the end.

**Command Prompt (cmd), this window only:**
```
set /p HF_TOKEN=Paste token and press Enter: 
fetch_emphysema_followup.bat
set HF_TOKEN=
```

**PowerShell, this window only (input hidden):**
```
$s = Read-Host "HF token" -AsSecureString
$env:HF_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
.\fetch_emphysema_followup.bat
Remove-Item Env:HF_TOKEN
```

**Git Bash, this shell only (input hidden):**
```
read -rs HF_TOKEN && export HF_TOKEN
cmd //c fetch_emphysema_followup.bat
unset HF_TOKEN
```

**Credential store (persistent, optional):** `huggingface-cli login` keeps the token in the Hugging Face credential file under
your user profile. It is outside the repository, but it persists and is plain text. Remove it with `huggingface-cli logout`.

Note (2026-12-21): a Hugging Face credential file already exists at `%USERPROFILE%\.cache\huggingface\token`.
- `huggingface_hub` uses it automatically when no token is passed.
- The project's fetch scripts for gated data require `HF_TOKEN` explicitly. No follow-up download has been run with the stored file.
- If you don't want it kept, run `huggingface-cli logout`.

## 3. Checking that access works (no token printed)

```
environments\vlm\Scripts\python.exe -c "import os; from huggingface_hub import HfApi; print(HfApi().whoami(token=os.environ['HF_TOKEN'])['name'])"
```
This prints the account name only. A 401 or 403 error means the token is wrong, or the CT-RATE terms are not accepted for that account.

## 4. Emphysema follow-up download (Phase 3 brief, sections 5 and 6)

**Status:** not run. It waits for the lead to confirm authorised access.

**What it fetches:** `fetch_emphysema_followup.bat` downloads 7 volumes to `<datasets>\ct_rate\em_followup`:
- the 6 pilot sources the EM2 audit could not check voxel by voxel;
- the sharp reconstruction of the minimal case.

**After the download:**
1. Re-run the audit:
   `.venv\Scripts\python.exe scripts\emphysema_audit.py --em1 runs\EM1_quant_pilot11_20261221_101538 --label pilot11_v3`.
   The audit now also looks in `em_followup\hf_cache`.
2. For that sharp reconstruction:
   - QC with the laterality check, then segmentation.
   - EM1 measurement.
   - The same-acquisition check (EM7 script).
   - Matched views (`scripts/emphysema_case_study.py`).
   - Model scores (PX04, PX05).

## Local token file (project lead, 2026-12-21)

The lead allowed one local file as an alternative to the environment variable: `.venv/hf_token.txt` (token only, no other text).
- `.venv*/` is in `.gitignore`, so the file never goes to GitHub. Do not copy it anywhere else.
- `scripts/ctrate_fetch_calibration.py` uses `HF_TOKEN` if set, otherwise this file. `fetch_emphysema_followup.bat` does not ask for a token when the file exists.
- To change the token: overwrite the file in your own terminal, e.g. `set /p T=Token: ` then `echo|set /p=%T%> .venv\hf_token.txt` (cmd). To remove it: delete the file.
- Check without printing the token: `environments\vlm\Scripts\python.exe -c "import huggingface_hub as h; h.auth_check('ibrahimhamamci/CT-RATE', repo_type='dataset'); print('ok')"` with `HF_TOKEN` set from the file.
- Status 2026-12-21: file created; the token belongs to the project account and CT-RATE access is granted (checked with `auth_check`, nothing downloaded).
