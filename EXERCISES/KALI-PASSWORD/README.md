# Kali — password recovery

Open `~/Desktop/PASSWORD` in the relevant Kali desktop session. The provisioner
downloads the supplied ZIPs and [John instructions](../../INSTALLFILES/TESTFILES/PASSWORD/John-readme.txt)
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
