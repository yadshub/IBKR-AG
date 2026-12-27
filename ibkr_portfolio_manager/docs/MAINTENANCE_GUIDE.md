# 🧹 Antigravity Maintenance Guide

Antigravity generates several types of temporary files during its operation, particularly browser recordings which can consume significant disk space over time. This guide explains how to monitor and clean up these files.

---

## 📊 Monitoring Usage

You can check the disk usage of Antigravity folders by running the maintenance script:

```powershell
# In the project root
.\maintenance\cleanup_antigravity.ps1 -AnalyzeOnly
```

### High-Impact Folders
| Folder | Content | Space Profile |
|--------|---------|---------------|
| `browser_recordings` | Videos of browser actions | **Very High** (GBs) |
| `scratch` | Temporary coding workspace | Low |
| `playground` | Temporary test files | Low |
| `brain/<id>/.system_generated` | Conversation logs | Medium |

---

## 🧼 Manual Cleanup

To safely remove temporary files older than 30 days, run:

```powershell
.\maintenance\cleanup_antigravity.ps1 -DaysToKeep 30
```

### What gets deleted?
1. **Videos**: Any video in `browser_recordings` older than the specified days.
2. **Scratchpad**: All files in `scratch` and `playground`.
3. **Old Logs**: System logs from conversations that haven't been touched in the specified period.

---

## ⚙️ Automated Cleanup (Optional)

To keep your system clean automatically, you can set up a Windows Scheduled Task:

1. Open **Task Scheduler**.
2. Create a **Basic Task** named "Antigravity Cleanup".
3. Trigger: **Weekly**.
4. Action: **Start a program**.
5. Program/script: `powershell.exe`
6. Arguments: `-ExecutionPolicy Bypass -File "F:\GitRepo\IBKR\maintenance\cleanup_antigravity.ps1" -DaysToKeep 14 -Quiet`

---

## ⚠️ Safety Notes
- **Brain Artifacts**: The script does **not** delete your primary artifacts (like implementation plans or walkthroughs) unless the entire conversation folder is extremely old.
- **Active Sessions**: Do not run cleanup while a dashboard or agent session is active.

---
*Last Updated: February 2026*
