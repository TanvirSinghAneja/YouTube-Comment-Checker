import json
import os
import re
from getpass import getpass
from datetime import datetime, timezone
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from tqdm.auto import tqdm
STATE_FILE = "analysis_progress.json"
MAX_RESULTS = 100
# ---------------- PHRASE INPUT ----------------
def get_phrases():
    print("\nEnter phrases or words to search.")
    print("You can enter one at a time or separate multiple with commas.")
    print("Press Enter on an empty line when finished.\n")
    phrases = []
    while True:
        line = input("Phrase(s): ").strip()
        if not line:
            break
        for phrase in line.split(","):
            phrase = phrase.strip()
            if phrase and phrase.lower() not in [p.lower() for p in phrases]:
                phrases.append(phrase)
    if not phrases:
        raise ValueError("You must enter at least one phrase.")
    return phrases
# ---------------- GENERAL FUNCTIONS ----------------
def save_state(state):
    state["last_saved"] = datetime.now(timezone.utc).isoformat()
    temporary_file = STATE_FILE + ".tmp"
    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump({k: v for k, v in state.items() if k != "_processed_ids"},
            file,
            ensure_ascii=False)
    os.replace(temporary_file, STATE_FILE)
def is_quota_error(error):
    if not isinstance(error, HttpError):
        return False
    try:
        body = json.loads(error.content.decode("utf-8"))
        reasons = {item.get("reason")
            for item in body.get("error", {}).get("errors", [])}
        return bool(reasons & {"quotaExceeded",
            "dailyLimitExceeded",
            "dailyLimitExceededUnreg"})
    except Exception:
        return False
def empty_stats(phrases):
    return {"comments_scanned": 0,
        "unique_matching_comments": 0,
        "phrase_occurrences": {p: 0 for p in phrases},
        "phrase_comments": {p: 0 for p in phrases}}
def add_comment(comment_id, comment_text, state, today, patterns):
    if comment_id in state["_processed_ids"]:
        return
    state["_processed_ids"].add(comment_id)
    state["processed_comment_ids"].append(comment_id)
    state["cumulative"]["comments_scanned"] += 1
    today["comments_scanned"] += 1
    matched = False
    for phrase, pattern in patterns.items():
        matches = pattern.findall(comment_text or "")
        if matches:
            matched = True
            today["phrase_occurrences"][phrase] += len(matches)
            state["cumulative"]["phrase_occurrences"][phrase] += len(matches)
            today["phrase_comments"][phrase] += 1
            state["cumulative"]["phrase_comments"][phrase] += 1
    if matched:
        today["unique_matching_comments"] += 1
        state["cumulative"]["unique_matching_comments"] += 1
# ---------------- YOUTUBE FUNCTIONS ----------------
def get_channel_details(youtube, channel_id):
    response = youtube.channels().list(part="snippet,contentDetails",
        id=channel_id).execute()
    if not response.get("items"):
        raise ValueError("Channel not found. Check the Channel ID.")
    channel = response["items"][0]
    return (channel["snippet"]["title"],
        channel["contentDetails"]["relatedPlaylists"]["uploads"])
def get_video_ids(youtube, playlist_id):
    video_ids = []
    token = None
    while True:
        response = youtube.playlistItems().list(part="contentDetails",
            playlistId=playlist_id,
            maxResults=50,
            pageToken=token).execute()
        for item in response.get("items", []):
            video_ids.append(item["contentDetails"]["videoId"])
        token = response.get("nextPageToken")
        if not token:
            break
    return video_ids
# ---------------- COMMENT ANALYSIS ----------------
def process_replies(youtube, thread_id, state, today, patterns, progress):
    while True:
        response = youtube.comments().list(
            part="snippet",
            parentId=thread_id,
            maxResults=MAX_RESULTS,
            pageToken=progress.get("reply_page_token"),
            textFormat="plainText"
        ).execute()
        for reply in response.get("items", []):
            add_comment(reply["id"],
                reply["snippet"].get("textDisplay", ""),
                state,
                today,
                patterns)
        progress["reply_page_token"] = response.get("nextPageToken")
        save_state(state)
        if not progress["reply_page_token"]:
            break
def scan_video(youtube, video_id, state, today, patterns):
    progress = state["video_progress"].setdefault(
        video_id,
        {
            "page_token": None,
            "thread_index": 0,
            "reply_page_token": None,
            "current_thread_id": None
        })
    while True:
        response = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=MAX_RESULTS,
            pageToken=progress["page_token"],
            order="time",
            textFormat="plainText"
        ).execute()
        threads = response.get("items", [])
        for index in range(progress["thread_index"], len(threads)):
            thread = threads[index]
            top_comment = thread["snippet"]["topLevelComment"]
            comment_id = top_comment["id"]
            add_comment(comment_id,
                top_comment["snippet"].get("textDisplay", ""),
                state,
                today,
                patterns)
            progress["current_thread_id"] = comment_id
            progress["thread_index"] = index
            save_state(state)
            if thread["snippet"].get("totalReplyCount", 0) > 0:
                process_replies(
                    youtube,
                    comment_id,
                    state,
                    today,
                    patterns,
                    progress
                )
            progress["reply_page_token"] = None
            progress["current_thread_id"] = None
            progress["thread_index"] = index + 1
            save_state(state)
        next_token = response.get("nextPageToken")
        if not next_token:
            break
        progress["page_token"] = next_token
        progress["thread_index"] = 0
        save_state(state)
    state["completed_videos"].append(video_id)
    state["video_progress"].pop(video_id, None)
    save_state(state)
# ---------------- RESULTS ----------------
def show_results(title, channel_name, total_videos, stats, phrases):
    print("\n" + "=" * 75)
    print(title.center(75))
    print("=" * 75)
    print(f"Channel: {channel_name}")
    print(f"Videos: {total_videos:,}")
    print(f"Comments scanned: {stats['comments_scanned']:,}")
    print(f"Unique matching comments: {stats['unique_matching_comments']:,}")
    print("-" * 75)
    print(f"{'TARGET PHRASE':<25}"
        f"{'OCCURRENCES':>22}"
        f"{'COMMENTS CONTAINING':>28}")
    print("-" * 75)
    for phrase in phrases:
        print(f"{phrase:<25}"
            f"{stats['phrase_occurrences'][phrase]:>22,}"
            f"{stats['phrase_comments'][phrase]:>28,}")
    print("=" * 75)
# ---------------- MAIN PROGRAM ----------------
def main():
    api_key = getpass("Enter your YouTube API key: ")
    channel_id = input("Enter Channel ID: ").strip()
    phrases = get_phrases()
    youtube = build("youtube", "v3", developerKey=api_key)
    channel_name, playlist_id = get_channel_details(
        youtube, channel_id)
    video_ids = get_video_ids(youtube, playlist_id)
    state = {
        "channel_id": channel_id,
        "channel_name": channel_name,
        "phrases": phrases,
        "video_ids": video_ids,
        "completed_videos": [],
        "video_progress": {},
        "processed_comment_ids": [],
        "cumulative": empty_stats(phrases)}
    state["_processed_ids"] = set()
    today = empty_stats(phrases)
    save_state(state)
    patterns = {phrase: re.compile(
            r"\b" + re.escape(phrase) + r"\b",
            re.IGNORECASE)
        for phrase in phrases}
    print(f"\nChannel: {channel_name}")
    print(f"Videos found: {len(video_ids):,}")
    try:
        for video_id in tqdm(
            video_ids,
            desc="Analysing videos",
            unit="video",
            bar_format="{l_bar}{bar}| {percentage:3.0f}%"
        ):
            if video_id in state["completed_videos"]:
                continue
            scan_video(
                youtube,
                video_id,
                state,
                today,
                patterns
            )
    except Exception as error:
        save_state(state)
        if is_quota_error(error):
            print("\nDaily YouTube quota reached.")
        else:
            print(f"\nAnalysis stopped because of an error: {error}")
        print("Your progress has been saved.")
    finally:
        show_results(
            "TODAY'S ANALYSIS",
            channel_name,
            len(video_ids),
            today,
            phrases
        )
        show_results(
            "CUMULATIVE ANALYSIS",
            channel_name,
            len(video_ids),
            state["cumulative"],
            phrases)
        print(f"\nSaved file: {STATE_FILE}")
if __name__ == "__main__":
    main()
