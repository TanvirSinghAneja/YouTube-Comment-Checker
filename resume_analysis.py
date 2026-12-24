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
# ---------------- GENERAL FUNCTIONS ----------------
def load_state():
    with open(STATE_FILE, "r", encoding="utf-8") as file:
        state = json.load(file)
    state["_processed_ids"] = set(state["processed_comment_ids"])
    return state
def save_state(state):
    state["last_saved"] = datetime.now(timezone.utc).isoformat()
    temporary_file = STATE_FILE + ".tmp"
    data = {
        key: value
        for key, value in state.items()
        if key != "_processed_ids"
    }
    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False)
    os.replace(temporary_file, STATE_FILE)
def is_quota_error(error):
    if not isinstance(error, HttpError):
        return False
    try:
        body = json.loads(error.content.decode("utf-8"))
        reasons = {
            item.get("reason")
            for item in body.get("error", {}).get("errors", [])
        }
        return bool(reasons & {
            "quotaExceeded",
            "dailyLimitExceeded",
            "dailyLimitExceededUnreg"
        })
    except Exception:
        return False
def empty_stats(phrases):
    return {
        "comments_scanned": 0,
        "unique_matching_comments": 0,
        "phrase_occurrences": {p: 0 for p in phrases},
        "phrase_comments": {p: 0 for p in phrases}
    }
# ---------------- YOUTUBE FUNCTIONS ----------------
def get_channel_details(youtube, channel_id):
    response = youtube.channels().list(
        part="snippet,contentDetails",
        id=channel_id
    ).execute()
    if not response.get("items"):
        raise ValueError("Channel not found.")
    channel = response["items"][0]
    return (
        channel["snippet"]["title"],
        channel["contentDetails"]["relatedPlaylists"]["uploads"]
    )
def get_video_ids(youtube, playlist_id):
    video_ids = []
    token = None
    while True:
        response = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=playlist_id,
            maxResults=50,
            pageToken=token
        ).execute()
        for item in response.get("items", []):
            video_ids.append(item["contentDetails"]["videoId"])
        token = response.get("nextPageToken")
        if not token:
            break
    return video_ids
# ---------------- COMMENT COUNTING ----------------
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
# ---------------- REPLIES ----------------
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
            add_comment(
                reply["id"],
                reply["snippet"].get("textDisplay", ""),
                state,
                today,
                patterns
            )
        progress["reply_page_token"] = response.get("nextPageToken")
        save_state(state)
        if not progress["reply_page_token"]:
            break
# ---------------- VIDEO ANALYSIS ----------------
def scan_video(
    youtube,
    video_id,
    state,
    today,
    patterns,
    refresh=False
):
    if refresh:
        # For completed videos, only inspect the newest page.
        progress = {
            "page_token": None,
            "thread_index": 0,
            "reply_page_token": None,
            "current_thread_id": None
        }
    else:
        progress = state["video_progress"].setdefault(
            video_id,
            {
                "page_token": None,
                "thread_index": 0,
                "reply_page_token": None,
                "current_thread_id": None
            }
        )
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
            top = thread["snippet"]["topLevelComment"]
            add_comment(
                top["id"],
                top["snippet"].get("textDisplay", ""),
                state,
                today,
                patterns
            )
            progress["current_thread_id"] = top["id"]
            progress["thread_index"] = index
            save_state(state)
            if thread["snippet"].get("totalReplyCount", 0) > 0:
                process_replies(
                    youtube,
                    top["id"],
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
        if refresh or not next_token:
            break
        progress["page_token"] = next_token
        progress["thread_index"] = 0
        save_state(state)
    if not refresh:
        if video_id not in state["completed_videos"]:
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
    print(
        f"{'TARGET PHRASE':<25}"
        f"{'OCCURRENCES':>22}"
        f"{'COMMENTS CONTAINING':>28}"
    )
    print("-" * 75)
    for phrase in phrases:
        print(
            f"{phrase:<25}"
            f"{stats['phrase_occurrences'][phrase]:>22,}"
            f"{stats['phrase_comments'][phrase]:>28,}"
        )
    print("=" * 75)
# ---------------- MAIN PROGRAM ----------------
def main():
    state = load_state()
    api_key = getpass("Enter your YouTube API key: ")
    youtube = build("youtube", "v3", developerKey=api_key)
    channel_name, playlist_id = get_channel_details(
        youtube,
        state["channel_id"]
    )
    latest_video_ids = get_video_ids(youtube, playlist_id)
    known_ids = set(state["video_ids"])
    new_videos = [
        video_id
        for video_id in latest_video_ids
        if video_id not in known_ids
    ]
    # Keep previously known videos and add new uploads.
    state["video_ids"] = list(dict.fromkeys(
        state["video_ids"] + new_videos
    ))
    state["channel_name"] = channel_name
    today = empty_stats(state["phrases"])
    patterns = {
        phrase: re.compile(
            r"\b" + re.escape(phrase.strip()) + r"\b",
            re.IGNORECASE
        )
        for phrase in state["phrases"]
    }
    save_state(state)
    print(f"\nChannel: {channel_name}")
    print(f"Videos currently on channel: {len(latest_video_ids):,}")
    print(f"New videos found: {len(new_videos):,}")
    print(f"Previously completed videos: {len(state['completed_videos']):,}")
    try:
        # First finish videos that were not completed earlier.
        pending = [
            video_id
            for video_id in state["video_ids"]
            if video_id not in state["completed_videos"]
        ]
        for video_id in tqdm(
            pending,
            desc="Resuming unfinished videos",
            unit="video",
            bar_format="{l_bar}{bar}| {percentage:3.0f}%"
        ):
            scan_video(
                youtube,
                video_id,
                state,
                today,
                patterns
            )
        # Then check the latest comment page of completed videos.
        completed = list(state["completed_videos"])
        if completed:
            start = state.get("refresh_cursor", 0) % len(completed)
            ordered = completed[start:] + completed[:start]
            for offset, video_id in enumerate(tqdm(
                ordered,
                desc="Checking recent comments",
                unit="video",
                bar_format="{l_bar}{bar}| {percentage:3.0f}%"
            )):
                scan_video(
                    youtube,
                    video_id,
                    state,
                    today,
                    patterns,
                    refresh=True
                )
                state["refresh_cursor"] = (
                    start + offset + 1
                ) % len(completed)
                save_state(state)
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
            len(latest_video_ids),
            today,
            state["phrases"]
        )
        show_results(
            "CUMULATIVE ANALYSIS",
            channel_name,
            len(latest_video_ids),
            state["cumulative"],
            state["phrases"]
        )
        print(f"\nUpdated file: {STATE_FILE}")
        print("Download this JSON file for your next run.")
if __name__ == "__main__":
    main()
