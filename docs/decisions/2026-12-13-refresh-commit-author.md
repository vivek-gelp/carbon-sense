# The refresh job signs its commit as vivek-gelp (13 Dec 2026)

The first deployment from `served-data` was blocked by Vercel: on the Hobby plan a private repository is built only for commits whose author is the account owner, and the job committed as "carbon-sense refresh".

Vivek chose (decision card, 13 Dec 2026) to have the job sign its daily commit with his GitHub name and no-reply address. The other options were Vercel Pro, or leaving the hosted site on the frozen month.

What this means, stated plainly:
- The daily commits on `served-data` carry Vivek's name although a job made them. The commit message says "by the refresh job (automated, run <id>)".
- Only his GitHub no-reply address is used, never a personal email. The job's permissions do not change.
- It exists to fit the Hobby plan's collaborator rule and so leans on that plan's terms; Hobby is also for non-commercial use. When Carbon Sense is sold or opened to paying users, move to Pro and change the two `git config` lines back.
