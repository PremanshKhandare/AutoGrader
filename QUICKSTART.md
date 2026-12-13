# AutoGrader quick start (Windows + WSL, or Ubuntu)

Run everything in the **Ubuntu terminal** (WSL), not PowerShell, unless a step says otherwise.
Replace `<windows-user>` with the name shown by `ls /mnt/c/Users/`.

## 0. Only if WSL is not installed yet (PowerShell as Administrator, then reboot)
```powershell
wsl --install -d Ubuntu-24.04
```
After the reboot, open **Ubuntu** from the Start menu and create your Linux user name and password.

## 1. One-time setup
```bash
sudo apt update && sudo apt install -y unzip
ls /mnt/c/Users/                                              # find <windows-user>
cp /mnt/c/Users/<windows-user>/Downloads/AutoGrader_profiles.zip ~/
#   (native Ubuntu PC instead of WSL:  cp ~/Downloads/AutoGrader_profiles.zip ~/)
cd ~ && unzip AutoGrader_profiles.zip
cd ~/AutoGrader
bash setup_ubuntu.sh --no-ollama                              # 5-10 min, asks for the Ubuntu password
```
Keep the folder in the Linux home (`~`), not on `/mnt/c` (much slower).

## 2. Every time you open a new terminal
```bash
cd ~/AutoGrader
source .venv/bin/activate                                     # prompt now starts with (.venv)
code .                                                        # optional: open in VS Code (needs the "WSL" extension)
```

## 3. Check the installation
```bash
python check_rules.py --all                                   # 15 lines starting with OK
python testgen.py profiles                                    # the 14 problems and their tests
```

## 4. Test cases: generate, review, run by hand
```bash
python testgen.py show multiply                               # the 12 cases: input + expected output
python testgen.py run multiply samples/multiply/multiply.c    # run every case: PASS / FAIL table
python testgen.py run multiply samples/multiply/multiply.c --case 10        # one case in detail
python testgen.py run multiply samples/multiply/multiply.c --input "65536 2"  # your own input
python testgen.py add multiply --input "-7 0" --note "zero on the right"    # keep an input as a case
python testgen.py remove multiply 13                          # delete a case
python testgen.py refresh multiply                            # after editing an NN.in by hand
python testgen.py generate multiply --force                   # regenerate (manual cases are kept)
python testgen.py generate --all                              # tests for every profile that has none
```
Every profile works the same way (`python testgen.py profiles` lists all 14):

| Area | Profiles |
|---|---|
| arithmetic / arrays | `add`, `subtract`, `multiply`, `divide`, `factorial`, `array_sum` |
| sorting | `sort_array` |
| dynamic programming | `coin_change`, `knapsack`, `rod_cutting` |
| backtracking | `n_queens`, `permutations` |
| graphs | `bfs_shortest_path`, `dijkstra` |

```bash
python testgen.py run sort_array samples/sort_array/sort_array_bad_comparator.c
python testgen.py run coin_change samples/coin_change/coin_change_greedy.c --case 07
python testgen.py run n_queens samples/n_queens/n_queens_no_diagonals.c
python testgen.py run dijkstra samples/dijkstra/dijkstra_good.c --input "3 2\n1 2 5\n2 3 7"
python coordinator.py samples/knapsack/knapsack_unbounded.c --no-llm
python coordinator.py samples/bfs_shortest_path/*.c --no-llm
```

## 5. Grade programs
```bash
python coordinator.py samples/multiply/multiply.c --no-llm             # profile picked from the file name
python coordinator.py samples/multiply/*.c --no-llm                    # several files at once
python coordinator.py uploads/main.c --profile multiply --no-llm       # any file name, choose the problem
python coordinator.py samples/multiply/multiply_good.c --rules rules.json --no-llm   # wrong profile -> flagged
code reports/multiply.txt                                              # the student report (also .json)
```

## 6. Your own program from Windows
```bash
mkdir -p ~/AutoGrader/uploads
find /mnt/c/Users/<windows-user>/Desktop /mnt/c/Users/<windows-user>/OneDrive /mnt/c/Users/<windows-user>/Downloads \
     -maxdepth 3 -iname "*.c" 2>/dev/null                    # find the real path of your .c file
cp "/mnt/c/Users/<windows-user>/OneDrive/Desktop/multiply.c" ~/AutoGrader/uploads/
python testgen.py run multiply uploads/multiply.c
python coordinator.py uploads/multiply.c --no-llm
```
Or in VS Code: right-click `uploads` -> New File -> paste the code.

## 7. Web interface
```bash
streamlit run main.py                                         # open http://localhost:8501 in the Windows browser
streamlit run main.py --server.port 8502                      # if port 8501 is busy
```
Tabs: **Grade one**, **Test cases** (generate / run each case / try your own input), **Batch**, **Rules editor**.
Stop the server with Ctrl+C.

## 8. Self-tests (optional, about 1.5 minutes)
```bash
pytest -q                                                     # about 2 minutes, ends with "98 passed"
```

## 9. Add a new problem
```bash
python testgen.py new divide                                  # creates problems/divide.py + profile/divide.json
#   fill in problems/divide.py (see problems/multiply.py) and the statement in profile/divide.json
python testgen.py generate divide
python testgen.py show divide
python coordinator.py divide.c --no-llm
```

## 10. Optional: local LLM (needs about 8 GB RAM and a few GB of disk)
```bash
bash setup_ubuntu.sh                                          # installs Ollama and pulls llama3.2:3b
ollama serve                                                  # in a second terminal, if it is not already running
python coordinator.py samples/multiply/multiply.c             # same commands, without --no-llm
```

## If something goes wrong
| Message | Fix |
|---|---|
| `unzip: command not found` | `sudo apt install -y unzip` |
| `python: command not found` / `No module named ...` | `source .venv/bin/activate` |
| `cp: cannot stat ...` | wrong path: use the `find` command in step 6 (Desktop is often under `OneDrive`) |
| `The sandbox needs Linux` | you are in PowerShell: use the Ubuntu terminal |
| `code: command not found` | install the "WSL" extension in VS Code on Windows, reopen Ubuntu |
| Very slow | the folder is on `/mnt/c`: move it to `~` |

More detail: README.md (section 6: profiles and test cases).
