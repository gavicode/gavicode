<p align="right">
  <a href="https://github.com/gavicode"><img alt="English (selected)" src="https://img.shields.io/badge/EN-English-22c55e?style=for-the-badge&labelColor=0e1511" /></a>
  <a href="README.pt-BR.md"><img alt="Ler em português" src="https://img.shields.io/badge/PT-Português-2c4234?style=for-the-badge&labelColor=0e1511" /></a>
</p>

<a href="https://gavicode.github.io"><img src="assets/en/hero.svg" width="100%" alt="Gabriel Souza (@GaviCode): IT automation, DevOps, security and privacy (DPO)" /></a>

<p align="center">
  <img alt="Profile views" src="https://komarev.com/ghpvc/?username=gavicode&style=flat-square&color=22c55e&label=profile+views" />
  <a href="https://github.com/gavicode?tab=followers"><img alt="Followers" src="https://img.shields.io/github/followers/gavicode?style=flat-square&logo=github&label=followers&color=22c55e&labelColor=0e1511" /></a>
  <a href="https://gavicode.github.io"><img alt="Portfolio" src="https://img.shields.io/badge/portfolio-gavicode.github.io-67e8f9?style=flat-square&labelColor=0e1511" /></a>
</p>

<img src="assets/en/follow.svg" width="100%" alt="Follow @GaviCode on social media" />

<p align="center">
  <a href="https://www.youtube.com/@gavicode" title="YouTube"><img src="assets/social/youtube.svg" width="72" alt="YouTube" /></a>&nbsp;
  <a href="https://www.tiktok.com/@gavicode" title="TikTok"><img src="assets/social/tiktok.svg" width="72" alt="TikTok" /></a>&nbsp;
  <a href="https://www.instagram.com/gavicode/" title="Instagram"><img src="assets/social/instagram.svg" width="72" alt="Instagram" /></a>&nbsp;
  <a href="https://www.threads.com/@gavicode" title="Threads"><img src="assets/social/threads.svg" width="72" alt="Threads" /></a>&nbsp;
  <a href="https://x.com/gavicode" title="X"><img src="assets/social/x.svg" width="72" alt="X" /></a>&nbsp;
  <a href="https://www.facebook.com/gavicode" title="Facebook"><img src="assets/social/facebook.svg" width="72" alt="Facebook" /></a>&nbsp;
  <a href="https://gavicode.substack.com" title="Substack"><img src="assets/social/substack.svg" width="72" alt="Substack" /></a>&nbsp;
  <a href="https://www.linkedin.com/in/gabrielvsouza/" title="LinkedIn"><img src="assets/social/linkedin.svg" width="72" alt="LinkedIn" /></a>&nbsp;
</p>

<img src="assets/en/focus.svg" width="100%" alt="Automation, security and data" />

## 🧰 Tools you can use

<table>
  <tr>
    <td width="50%"><a href="https://github.com/gavicode/GaviTax"><img src="assets/en/projects/GaviTax.svg" width="100%" alt="GaviTax" /></a></td>
    <td width="50%"><a href="https://github.com/gavicode/GaviShield-AI"><img src="assets/en/projects/GaviShield-AI.svg" width="100%" alt="GaviShield-AI" /></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://github.com/gavicode/GaviHunt"><img src="assets/en/projects/GaviHunt.svg" width="100%" alt="GaviHunt" /></a></td>
    <td width="50%"><a href="https://github.com/gavicode/GaviCNPJ"><img src="assets/en/projects/GaviCNPJ.svg" width="100%" alt="GaviCNPJ" /></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="https://github.com/gavicode/GaviMask"><img src="assets/en/projects/GaviMask.svg" width="100%" alt="GaviMask" /></a></td>
    <td width="50%"><a href="https://github.com/gavicode/GaviSQL"><img src="assets/en/projects/GaviSQL.svg" width="100%" alt="GaviSQL" /></a></td>
  </tr>
</table>

<details>
<summary><b>+ 9 more tools</b></summary>
<br />

| Project | What it does |
| :--- | :--- |
| [GaviLGPD](https://github.com/gavicode/GaviLGPD) | LGPD/GDPR record of processing as one YAML per process, checked on every change. Builds a risk matrix and a draft DPIA. |
| [GaviSync](https://github.com/gavicode/GaviSync) | Pulls only what changed from OData APIs and saves the bookmark only after the database confirms the write. Daily key-only check finds what's missing. |
| [GaviAccess](https://github.com/gavicode/GaviAccess) | Read-only Active Directory access review: stale accounts, passwords that never expire, disabled users still in admin groups. One report sorted by severity. |
| [GaviNota](https://github.com/gavicode/GaviNota) | Checks NF-e keys, reads XMLs, sorts them by month and tells you which invoices are missing from a folder. |
| [GaviOps](https://github.com/gavicode/GaviOps) | 15 real troubleshooting cases for Windows/AD, Linux, Docker and Nginx mTLS, with the scripts that fixed them. |
| [GaviWatch](https://github.com/gavicode/GaviWatch) | Tells a busy queue from a stuck one, so the alert only fires when something is really wrong. |
| [GaviClean](https://github.com/gavicode/GaviClean) | Windows cleanup app that never deletes anything without showing you first. Restore point in one click. |
| [GaviMail](https://github.com/gavicode/GaviMail) | Moves email and contacts between Thunderbird and Outlook in both directions, keeping folders, dates and attachments. |
| [gavicode.github.io](https://github.com/gavicode/gavicode.github.io) | My portfolio. Live simulations, a terminal, `Ctrl+K`, 30-second demos and real cases told as problem → fix → result. |

</details>

## 🏭 In production

<img src="assets/en/infra.svg" width="100%" alt="Infrastructure Topology Map: fleet agent, Sales Retransmission watchdog, Warehouse Picking KPIs, CCTV tickets and alerts" />

<details>
<summary><b>11 production cases with private code</b></summary>
<br />

The code isn't public, so here is what each one solved, with names and data left out.

| Case | What it solved |
| :--- | :--- |
| Service topology map | Links sites, sectors, servers and services, so an outage points to its cause. |
| Sales retransmission | Finds the stuck batch and the record that failed, and resends it safely. |
| Warehouse picking KPIs | Shows throughput and waiting time at each picking stage. |
| Windows fleet agent | Watches ~400 machines over WebSocket with mTLS, runs remote commands and updates itself. |
| Replication watchdog | Reads SQL Server queues without writing to the ERP and tells heavy load from a real stall. |
| Tickets + CCTV | Fetches the footage from the recorder and attaches it to the ticket, retrying when a site is offline. |
| Content copilot | Turns voice notes and screenshots into posts, and blocks any image that shows a password, email or internal IP. |
| Privacy and web security | LGPD/GDPR program as DPO, plus OWASP Top 10 testing with a fix plan. |
| ERP and system rollouts | Requirements, acceptance tests, parallel cutover and training, as Product Owner. |
| E-invoice intake hub | Receives XMLs by email, requeues stuck invoices and downloads only what is missing each day. |
| Time-boxed database access | Creates access with an end time, cuts it on schedule and sends after-hours requests for approval. |

</details>

## 📊 Activity

<img src="https://raw.githubusercontent.com/gavicode/gavicode/output/top.svg" width="100%" alt="gavicode-top: an htop-style monitor of my GitHub. CPU meters per area (automation, security, data), commits per week and repositories listed as processes" />

<img src="https://raw.githubusercontent.com/gavicode/gavicode/output/stats.svg" width="100%" alt="GitHub activity: contributions, streaks, commits by hour and top languages" />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/gavicode/gavicode/output/contrib-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/gavicode/gavicode/output/contrib-light.svg" />
  <img alt="Animated contribution graph: GAVICODE written in cells, an avatar placing the year contributions and a snake eating them" src="https://raw.githubusercontent.com/gavicode/gavicode/output/contrib-light.svg" />
</picture>

## 🛠️ Stack

<img src="assets/en/stack.svg" width="100%" alt="Stack: Python, TypeScript, JavaScript, C#, PowerShell, Bash, SQL Server, PostgreSQL, Docker, Windows Server, Active Directory, Linux, LGPD, GDPR, DPO, OWASP Top 10, MITRE ATT&amp;CK and more" />

## 🎬 Latest videos & posts

<!-- LATEST:START -->
- **YouTube** · [Microsoft Ships WinApp CLI 0.9 with DevTools and Hot Reload for Microsoft.UI.Reactor](https://www.youtube.com/shorts/pVYvkzcD8Eo) <sub>Dec 26, 2026</sub>
- **YouTube** · [HashiCorp Connects Terraform and IBM Concert to Turn Infrastructure Risk Insights into Action](https://www.youtube.com/shorts/nb7qdY9R-RA) <sub>Dec 25, 2026</sub>
- **YouTube** · [HashiCorp Connects Terraform and IBM Concert to Turn Infrastructure Risk Insights into Action](https://www.youtube.com/watch?v=I2dwq85yFWQ) <sub>Dec 25, 2026</sub>
- **YouTube** · [HashiCorp Connects Terraform and IBM Concert to Turn Infrastructure Risk Insights into Action](https://www.youtube.com/shorts/zoLzMtCrFuo) <sub>Dec 25, 2026</sub>
- **YouTube** · [Singapore healthcare data breach impacts 1.1 million people](https://www.youtube.com/shorts/oplgernNrXM) <sub>Dec 25, 2026</sub>
<!-- LATEST:END -->

---

<details>
<summary>👋 <b>About me</b></summary>
<br />

I'm Gabriel, the IT guy who'd rather write a script than do the same thing twice. Most of what's here started as a problem that kept coming back at work: I build the tool, run it in production, and when it's useful to someone else, I open it up here.

Day to day that means Python, TypeScript, SQL Server and PowerShell; Windows Server and Active Directory across ~80 sites; and LGPD/GDPR wearing the DPO hat.

B.Sc. in Computer Science, postgrad in Information Security, MBA in Process Management, cybersecurity specialization at UTFPR (in progress), and a volunteer on the APDADOS Security Committee since 2021.

I work remotely and async, in Portuguese and English. You can reach me on [LinkedIn](https://www.linkedin.com/in/gabrielvsouza/).

</details>
