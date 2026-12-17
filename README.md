## For refresh token 
uv run python scripts/get_refresh_token.py

## To run poller
uv run watchfiles ".\.venv\Scripts\python.exe -m app.poller" app .env

## Testing
Email	Expected
"Which paddle board should I get? I weigh 90 kg." -	Reply recommending the 11' board
"My board loses air overnight." -	Reply with the valve check steps
"Panel 4 of my HP-S3 is cracked. Order 112-4839201-5528341." - 	Acknowledgement, label needs-human, proposed_action is ship-panels
"I want my money back, this is ridiculous." - Acknowledgement, label needs-human

## eval prompt
we have a basic setup for an evaluation script, but I noticed that
sometimes when I run it, we don't get a perfect 100% score all the time, and also sometimes we get a model connection error.
Can you do two things?
First of all, check when the model connection error happens, why that is happening, and then maybe see if we need to handle the loop a little bit more gracefully around the API.
And can you also adjust the prompting very minimal in such a way that we always get like a perfect score on the cases that we have over here.
This is important without overfitting on the exact examples 
but rather diagnosing why the agent gets it wrong

Can you please also check that and know that the outputs can be a little bit different per model run?
So you may need to run it two times in order to be right

## Running evaluations

Run `uv run python -m evals.run_evals` from this project directory. The script retries transient
model connection/server failures once and reports provider rate limits without retrying; evaluation
results depend on the configured model account's request quota.


## After deployment: to run again 
If you paused/suspended it on Render:

Open Render Dashboard → ai-customer-support → Settings and click Resume Web Service.
Turn your cron-job.org / UptimeRobot /health monitor back on.
Open https://ai-customer-support-98ne.onrender.com/health to confirm {"status":"ok","poller":"running"}.

## If you deleted the service on Render:
In Render Dashboard → New + → Blueprint, select NethanT4/Gmail-AI again, paste the 5 secrets from .env, deploy, and re-add the /health ping.
