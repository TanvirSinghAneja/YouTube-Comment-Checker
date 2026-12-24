# YouTube Comment Checker

A Python project that analyses comments across a YouTube channel to find specific words or phrases.

Instead of manually opening videos and searching through their comments, this program automatically scans comments and replies, counts keyword occurrences, and generates a summary.

The project uses the **YouTube Data API v3** and can be run entirely through **Google Colab**.

## Features

- Analyse comments across an entire YouTube channel.
- Search for multiple words or phrases at once.
- Count total occurrences of each phrase.
- Count how many comments contain each phrase.
- Avoid counting the same comment more than once.
- Include comment replies in the analysis.
- Display the channel name and total number of videos.
- Show percentage-based progress bars.
- Save progress automatically when the API quota is exhausted.
- Resume unfinished analysis on another day.
- Detect newly uploaded videos and check for recent comments on previously analysed videos.
- Display both daily and cumulative results.

## Project Files

The project uses two Python scripts:

| File | Purpose |
|---|---|
| `youtube_comment_checker.py` | Starts a fresh channel analysis. |
| `resume_analysis.py` | Continues an earlier analysis using the saved JSON file. |
| `analysis_progress.json` | Stores progress, processed comment IDs and cumulative results. |

The JSON file is generated automatically when the first script runs.

---

# Getting Started

## Step 1 — Create a Google Cloud Project

First, we need a YouTube API key.

Search for **Google Cloud Console** and open the official website:

https://cloud.google.com/cloud-console

Make sure you are logged into your Google account.

<img width="1912" height="385" alt="Google Cloud Console" src="https://github.com/user-attachments/assets/9e0458ca-341c-451d-9af0-67a58544c93f" />

Select **Console** in the top-right corner.

<img width="1912" height="840" alt="Google Cloud Console dashboard" src="https://github.com/user-attachments/assets/5e56bee1-be84-457c-a23d-68be8a1dd85a" />

## Step 2 — Enable YouTube Data API v3

Once the console opens:

1. Use the search bar at the top.
2. Search for `YouTube Data API v3`.
3. Select the API.

<img width="1526" height="212" alt="Search YouTube Data API" src="https://github.com/user-attachments/assets/80483124-64b8-4003-94f0-709886e8aed8" />

Click **Enable**.

<img width="1897" height="855" alt="Enable YouTube Data API" src="https://github.com/user-attachments/assets/e90aa4f2-37f2-49a9-88b7-4fab151ec26c" />

## Step 3 — Generate Your API Key

After enabling the API:

1. Open the Credentials section.
2. Select Create Credentials.
3. Choose API Key.
4. Copy the generated key.

<img width="1567" height="697" alt="Google Cloud API page" src="https://github.com/user-attachments/assets/56d55176-0688-4336-ba90-be087700caa4" />

<img width="1555" height="922" alt="Google Cloud API credentials" src="https://github.com/user-attachments/assets/60374560-dec4-413b-8bcb-a58ab8d54c16" />

**Important security note:**

- Never upload your API key to GitHub.
- Do not share it publicly.
- Restrict the key to the YouTube Data API v3.
- You can disable or delete the key when you no longer need it.

---

## Step 4 — Find the YouTube Channel ID

Open the YouTube channel you want to analyse.

For example:

<img width="1380" height="800" alt="Example YouTube channel" src="https://github.com/user-attachments/assets/31689091-292b-4d09-b2be-feeba2a87712" />

1. Click **More** on the channel page.
2. Scroll down to the channel sharing option.
3. Select **Share channel**.

<img width="722" height="837" alt="Share YouTube channel" src="https://github.com/user-attachments/assets/3ab2cd24-118b-443f-a589-4529b5494c22" />

Select **Copy Channel ID**.

<img width="320" height="240" alt="Copy Channel ID" src="https://github.com/user-attachments/assets/a1b3b324-ff8f-4596-b5a0-f10d03d36da0" />

Keep this ID ready. You will need it when running the program.

---

# Running the Project

## Step 5 — Open Google Colab

The project can be run using Google Colab without installing Python on your computer.

Open:

https://colab.research.google.com/

Create a new notebook.

Install the required libraries by running:

```python
!pip install google-api-python-client tqdm
```

Download the two Python files from this repository:

- `youtube_comment_checker.py`
- `resume_analysis.py`

Upload the required script to your Colab session using the Files panel.

## Step 6 — Run Your First Analysis

Open `youtube_comment_checker.py` in Colab and copy its contents into a code cell.

Run the cell.

You will be asked for:

1. Your YouTube API key.
2. The YouTube Channel ID.
3. The words or phrases you want to search for.

### Adding Search Phrases

You can enter phrases individually or several together, separated by commas.

For example:

```text
Phrase(s): charlie chaplin
Phrase(s): classic comedy
Phrase(s): legend, funny, comedy
Phrase(s):
```

Press Enter on an empty line when you have finished entering your phrases.

The program will then start analysing the channel.

## Step 7 — Understanding the Results

The program displays two result sections.

### Today's Analysis

Shows the results from the current run:

- Comments analysed today.
- Unique matching comments.
- Total occurrences of each phrase.
- Number of comments containing each phrase.

### Cumulative Analysis

Shows the combined results from all previous runs and the current run.

This allows you to continue analysing a large channel over multiple days without losing previous results.

---

# Resuming Analysis

## Step 8 — Understanding the Daily API Limit

The YouTube Data API has a default daily quota of **10,000 units** for the relevant API operations.

The quota resets daily at midnight Pacific Time. The corresponding time in India varies slightly with daylight saving time.

Some relevant API costs:

| API Operation | Quota Cost |
|---|---:|
| `channels.list` | 1 unit per request |
| `playlistItems.list` | 1 unit per request |
| `commentThreads.list` | 1 unit per request |
| `comments.list` | 1 unit per request |

Each request can retrieve a page of results, so the total number of comments you can analyse depends on the number of pages and replies that need to be fetched.

A large channel may exceed the daily quota.

When the quota is exhausted, the program saves its progress in:

`analysis_progress.json`

You do not need to start the analysis from the beginning.

## Step 9 — Continue the Analysis the Next Day

When the daily quota runs out:

1. Download `analysis_progress.json` from Colab.
2. Keep the file safe.
3. Open a new Colab session when you are ready to continue.
4. Upload `resume_analysis.py`.
5. Upload the latest `analysis_progress.json`.
6. Run `resume_analysis.py`.
7. Enter your API key.

The program will:

- Load the previous progress.
- Continue unfinished videos.
- Find newly uploaded videos.
- Check recent comments on previously completed videos.
- Avoid counting previously processed comment IDs again.
- Update the cumulative results.

Once the run ends, download the updated JSON file again.

**Always use the latest JSON file for the next run.**

Repeat this process until the channel analysis is complete.

---

# Understanding the Progress Bar

Both programs display percentage-based progress bars.

For example:

```text
Analysing videos:  ████████░░░░░░░░  50%
```

The percentage represents the videos completed in the current task.

It does not represent the percentage of all comments because YouTube does not provide a reliable total comment count for an entire channel.

---

# Important Limitations

1. **Daily quota:** The YouTube API has a limited daily quota. Large channels may require multiple days of analysis.

2. **Unavailable comments:** Comments may be unavailable if the video has disabled comments, been removed, or is otherwise inaccessible.

3. **Replies:** The program retrieves replies through the API. The number of API requests depends on how many replies and pages need to be fetched.

4. **Recent comments:** The resume script checks the newest comment page of previously completed videos. If more than one page of new comments has appeared since the previous check, some older new comments may not be detected by that refresh.

5. **Phrase consistency:** Keep the same search phrases between runs. Changing the phrases does not automatically recalculate historical results.

6. **Progress file:** Do not delete or replace `analysis_progress.json` with an older copy if you want to preserve your latest results.

7. **API access:** The program only reads publicly accessible YouTube information through the API. It does not post, edit, or delete comments.

---

## Technologies Used

- Python
- YouTube Data API v3
- Google API Python Client
- Regular Expressions (`re`)
- JSON
- tqdm
- Google Colab

## AI Assistance and Learning

AI tools were used during the development of this project to help generate code, troubleshoot errors, and improve its functionality.

I am actively learning the Python concepts and API workflows used in this project. My goal is not just to build a working application, but also to understand how each component works and gradually become capable of developing and maintaining it independently.

This project is part of my ongoing journey of learning Python through practical, real-world projects.

## Author

**Tanvir Singh Aneja**

GitHub: https://github.com/TanvirSinghAneja
