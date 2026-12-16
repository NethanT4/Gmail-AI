test1

to run poller
uv run watchfiles ".\.venv\Scripts\python.exe -m app.poller" app .env


eval prompt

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