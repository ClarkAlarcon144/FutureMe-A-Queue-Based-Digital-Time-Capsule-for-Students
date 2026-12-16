# FutureMe – Setup Instructions

A queue-based digital time capsule for students.

## Prerequisites
- Python 3.10 or later
- Git

## STEPS FOR USING THE APPLICATION

**1. Create an Account**

Open the FutureMe website and register by providing the required account information. Once registered, log in using your credentials.

**2. Log In to Your Account**

Enter your registered email and password to access your account.

**3. Navigate the Home Page**

After logging in, you will be directed to the Home Page. Here, you can view your dashboard and access the website's main features.

**4. Create a Time Capsule**

Navigate to the *Write a Letter* page. Enter the title and message you want to send to your future self.

**5. Set the Opening Date**

Choose the date when you want your time capsule to become available. Your letter will remain locked until its scheduled opening date.

**6. Attach Images (Optional)**

You may attach images to your letter as additional memories. You can preview the selected images before saving your capsule.

**7. Save Your Time Capsule**

Review the details of your letter, then click the **Save** button to store your time capsule.

**8. View Your Letters**

Navigate to *My Letters* to see the time capsules you have created. You can check their details and opening dates.

**9. Open Your Time Capsule**

Once the scheduled opening date arrives, you can access your time capsule and read the message you wrote to your future self. Any attached images will also be available for viewing.

**10. Manage Your Memories**

You can revisit your opened time capsules through the Memories section on the Home Page.

**11. Update Your Profile**

Navigate to the Profile page to view or update your account information.

**12. Toggle Dark Mode (Optional)**

Use the dark mode toggle to switch between light and dark themes according to your preference.

**13. Log Out**

When you are finished using the application, click the **Log Out** option to securely end your session.


## STEPS FOR CODING ANYTHING (READ THIS FIRST BEFORE DOING ANYTHING GUYS)

**1. Get the latest changes from the main branch (DO THIS BEFORE DOING ANYTHING)**
```bash
git checkout main
git pull origin main
```

**2. Create your own feature branch (DO THIS BEFORE DOING ANYTHING)**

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