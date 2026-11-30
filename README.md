# PassGuard: Password Strength Analyzer & Security Awareness Tool
Cyber Security Internship project, Wyntrix Innovation OPC Private Limited
Intern: Kishore P

Built with Python (Flask), Bootstrap 5.3.2 (served locally), plain JavaScript and ReportLab.

## 1. How to run
Requires Python 3.9 or newer. The first run needs internet to install packages.

- **Windows:** double-click `run.bat`
- **Linux / macOS:** `sh run.sh`
- **Manual:** `pip install -r requirements.txt` then `python app.py`

Open http://127.0.0.1:5000 . Stop with `Ctrl+C`.
If port 5000 is busy (common on macOS), set the `PORT` environment variable, e.g. `PORT=5050 sh run.sh`.

Run tests: `python -m pytest -q`

## 2. Features
| Requirement | Where it is |
|---|---|
| Password strength analysis | Live score, rating, meter, entropy, crack-time estimates |
| Security recommendations | Advice based on the weaknesses found |
| Complexity validation | 8-point checklist and a separate NIST checklist |
| Common password detection | Local blocklist, including disguises like `P@ssw0rd123` |
| Awareness tips | Tip cards and a 5-question quiz |
| User-friendly interface | Responsive Bootstrap pages with light and dark mode |
| Report generation | PDF and TXT, without the password |
| Random suggestions | Analyzer panel and Generator page, using `secrets` |

## 3. Application workflow
![Workflow](docs/workflow.png)

1. The user types a password (the page waits 250 ms after typing stops).
2. The browser POSTs it as JSON to the Flask server on the same computer.
3. The server validates it (1 to 128 characters, request up to 8 KB).
4. It counts character types and unique characters.
5. It checks the blocklist: exact match, then leetspeak and added digits/symbols.
6. It detects words, sequences, repeats, repeated blocks, keyboard walks, years and personal details.
7. It finds the cheapest way to explain the password as patterns plus random characters (dynamic programming). This gives estimated bits.
8. Score = bits x 1.25 (maximum 100), then caps are applied.
9. It returns the rating, checklists, warnings, tips and crack-time estimates.
10. The user can take a new random suggestion, download a report or visit the Awareness page.

### Scoring
| Score | Rating |
|---|---|
| 0-19 | Very Weak |
| 20-39 | Weak |
| 40-59 | Fair |
| 60-79 | Strong |
| 80-100 | Very Strong |

| Condition | Maximum score |
|---|---|
| Exact common password | 10 |
| Disguised common password | 30 |
| Under 8 characters | 25 |
| 8-11 characters | 59 |
| "Word + number" shape | 38 |
| Contains personal information | 39 |

## 4. Folder structure
```
password-analyzer/
  app.py              Routes, security headers, error handling
  core/
    analyzer.py       Strength engine
    common.py         Common-password detection
    generator.py      Secure random suggestions
    report.py         PDF and TXT reports
    wordlist.py       Word list loader
  data/               Blocklist, word list, tips and quiz
  templates/          HTML pages (Bootstrap)
  static/             CSS, JavaScript (theme.js = light/dark), local Bootstrap files
  THIRD_PARTY_NOTICES.md  Credits and licence for included code
  tests/test_app.py   Automated tests
  docs/               Workflow diagram
  run.bat, run.sh, requirements.txt
```

### How the files are linked
| Page (template) | Route in `app.py` | Own script |
|---|---|---|
| `index.html` | `/` | `analyzer.js` |
| `generator.html` | `/generator` | `generator.js` |
| `awareness.html` | `/awareness` (data: `data/awareness.json`) | `awareness.js` |
| `workflow.html` | `/workflow` | none |

All pages extend `base.html`, which loads Bootstrap, `style.css`, `theme.js` and `common.js`. Links use Flask's `url_for`.

Python imports: `app.py` uses `core/analyzer.py`, `generator.py` and `report.py`. `analyzer.py` uses `common.py` and `wordlist.py`; `generator.py` and `common.py` also use the word list loader.

### Light and dark mode
Use the button in the top bar. On first visit the app follows your device setting. After you click, your choice is saved in the browser (only `light` or `dark` is stored). If storage is blocked, the choice may not carry to other pages.

## 5. API
| Method | URL | Purpose |
|---|---|---|
| POST | `/api/analyze` | `{"password": "...", "personal": ["..."]}` |
| GET | `/api/suggest` | Three suggestions |
| POST | `/api/generate` | Five passwords with chosen settings |
| POST | `/api/report/pdf` or `/api/report/txt` | Download a report |

## 6. Security design
- The application does not save or log passwords; there is no database.
- The server listens only on `127.0.0.1`, with debug mode off.
- Passwords travel in POST bodies, not URLs. API responses and reports do not include the analysed password.
- Content Security Policy, anti-framing, no-sniff and no-store headers are set.
- The page inserts dynamic text with `textContent`, which prevents script injection.
- Suggestions use `secrets`, not the predictable `random` module.
- Local use only. Hosting it online would need HTTPS, a production server and rate limiting.

## 7. Standards
Based partly on [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b/authenticators): at least 15 characters for single-factor passwords (8 within MFA), allow at least 64, check a blocklist, allow paste and password managers, no forced periodic changes.
NIST says verifiers must **not** impose composition rules. The complexity checklist is included because the project asks for it, for education. The score, caps and 12-character checklist item are this project's own choices. This is not a NIST compliance tool.

## 8. Limitations
- The blocklist is a small hand-made list (a few hundred entries), **not** a breach database. "No match" does not mean a password has never leaked. You can add entries to `data/common_passwords.txt` (restart afterwards).
- The word list is small, so names and words outside it can be **overrated**. For example, a famous quote made of unknown words may score high.
- Entropy and crack times are rough estimates.

## 9. Future enhancements
Breached-password check using a k-anonymity service (such as Have I Been Pwned), a larger dictionary or the zxcvbn library, and more languages.

## 10. Single-file HTML version
Double-click `standalone/PassGuard.html`. It needs no Python, installation or internet.
- Password logic is a JavaScript port (`standalone/src/engine.js`); suggestions use `crypto.getRandomValues`.
- Reports: **Download TXT**, or **Print / Save as PDF** using the browser's print window.
- Sections 6 and 5 above (server security headers and API) apply to the Flask version only. This file blocks outside connections with a Content Security Policy, which here has to allow inline scripts and styles.
- To rebuild after changing templates, CSS or data: `python standalone/src/build.py`. Changes to the Python logic or `static/js` must also be copied into `standalone/src/`.
