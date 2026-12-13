# OFFSEC-001.02 · Kali — password recovery

**Exercise code:** OFFSEC-001.02 · **Difficulty:** 02 — Easy / medium.

## Lab requirements

- Kali01/02 with John/zip2john and the training ZIP files.
- No live target VM, Wazuh or network sensor is required.

## CyberLab preparation

### Required components and network

Use Kali desktop only; no live victim or network service is required. Check `john --list=build-info`, `command -v zip2john` (it may be installed under the John package share directory) and an archive reader. Inspect `~/Desktop/PASSWORD`; if absent, use the complete download block below for the supplied ZIPs and John-readme.txt. Install missing reviewed distribution packages before continuing. Copy one sample to your own work folder, verify it exists and the hash-extraction tool runs. Do not treat archive filename difficulty as a runtime guarantee.

### Setup before starting

Follow the explicit host/tool/start steps above and the setup commands in this page. No additional service is started automatically.

### Ready check and reset

Prove the stated normal baseline before the task. Stop only the temporary test components and restore your own changes afterwards.

Open `~/Desktop/PASSWORD` in the relevant Kali desktop session. The provisioner
downloads the supplied ZIPs and [John instructions](../../../../INSTALLFILES/TESTFILES/PASSWORD/John-readme.txt)
for the lab users. Work on copies of the supplied files, extract the ZIP hash
with `zip2john`, then use John the Ripper. Record candidate strategy, elapsed time
and whether the recovered password actually opens the archive. Compare ordinary
ZIP and AES samples; filename difficulty labels are not runtime guarantees.

Missing files can be downloaded on Kali without rebuilding the VM:

```bash
mkdir -p ~/Desktop/PASSWORD
cd ~/Desktop/PASSWORD
BASE=https://raw.githubusercontent.com/EUD-cyber/eud-cyber/main/INSTALLFILES/TESTFILES/PASSWORD
for file in John-readme.txt easy.zip simple.zip simpleAES.zip medium.zip mediumAES.zip hard.zip hardAES.zip; do
  curl -fL --retry 3 "$BASE/$file" -o "$file"
done
```

The original instructions are in Danish. See their upstream John documentation
link for options; verify `john`/`zip2john` are installed before the exercise.
