# FutureMe – Setup Instructions

A queue-based digital time capsule for students.

## Prerequisites
- Python 3.10 or later
- Git


## STEPS FOR CODING ANYTHING (READ THIS FIRST BEFORE DOING ANYTHING GUYS)

**1. Get the latest changes from the main branch**
```bash
git checkout main
git pull origin main
```

**2. Create your own feature branch**

# IF CREATING A NEW BRANCH
Use a descriptive name based on the feature you're working on.
```bash
git checkout -b feature/your-feature-name
```

# IF EXISTING BRANCH
```bash
git checkout feature/your-feature-name
```

**3. Update your feature branch with the latest main (UPDATE: DO THIS BEFORE CODING ANYTHING)**
```bash
git merge main
```



**4. Save your changes (UPDATE: DO THIS AFTER YOU'RE DONE CODING)**
```bash
git add .
git commit -m "Describe your changes"
```

**4. Push your branch to GitHub**
```bash
git push origin feature/your-feature-name
```

**5. Create a Pull Request**

Once your work is finished, create a Pull Request on GitHub to merge your feature branch into `main`. Wait for review and approval before merging.

**Note:** Do not commit directly to `main`. Each contributor should work on their own feature branch.



## Installation

**1. Clone the repository**
```bash

git clone <repository-url>
cd FutureMe-A-Queue-Based-Digital-Time-Capsule-for-Students

```

**2. Create a virtual environment**
```bash

py -m venv .venv

```

**3. Activate the virtual environment**

Windows (PowerShell):
```powershell
.venv\Scripts\Activate.ps1
```

Windows (Command Prompt):
```cmd
.venv\Scripts\activate.bat
```

macOS / Linux:
```bash
source .venv/bin/activate
```

**4. Install dependencies**
```bash
pip install -r requirements.txt
```

**5. Run the application**

```bash
python app.py
```

**6. Open the website**

Visit the following address in your browser:

http://127.0.0.1:5000/


## Notes
- Make sure your virtual environment is activated before installing dependencies or running the application.
- If PowerShell blocks script execution, run:

  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```
  
- To deactivate the virtual environment:
  ```bash
  deactivate
  ```

## Letter history
- Save letters from **Write a Letter** to keep them in the **My Letters** history.
- Search saved letters by title or content, or filter by upcoming and ready-to-open delivery dates.
- Open any letter from its history card to read the full text, including letters dated in the future.
- Edit a saved letter's title, delivery date, and content, or delete it from its history or detail page.
- Letter data is stored in `instance/futureme.sqlite3` and remains available after restarting the app.


## Shared CSS
Sa base.css, may ganto na

```bash
:root {
    --background: #ffffff;
    --text: #222222;
    --card: #f5f5f5;
}
```

Yung may -- yung gagamitin and papalitan ng colors

- Kapag gagamitin yung css for anything, dapat ganto. Example:
```bash
.card {
    background-color: var(--card);
    color: var(--text);
}
```

Instead of:
```bash
.card {
    background-color: #f5f5f5;
    color: #222222;
}
```

Why? Because when dark mode changes the variables, everyone's components can adapt automatically. (Tanongin niyo nalang si ai kung paano gagamitin yung mga established code natin)


## Role Assignments

Authentication: 
```bash
Signup, login, account creation - Gian
```

Home page:
```bash
Dashboard, navigation, memories  - Ronald
```

Letter creation:
```bash
Letter editor, formatting, scheduling  - Clark
```

My Letters:
```bash
Letter history, viewing, filtering  - Ranley
```

Profile:
```bash
User information, profile editing - Tayag
```

Dark mode:
```bash
Theme switching, persistent preference - Charles
```

UI integration:
```bash
Shared CSS, base template, reusable   components    - Clark
```