import re  
from googleapiclient.discovery import build # This helps import the API

API_KEY='PASTE_YOUR KEY'

CHANNEL_ID = "UCCgS_0yaZqsHj2dLCc34ETA" # From your choice of channel

TARGET_PHRASES = ["charlie chaplin","classic comedy","words","without laughing ","legend"]
# you can add however many you want to search

youtube = build("youtube", "v3", developerKey=API_KEY) # this helps authenticate your API Key 

def get_uploads_playlist_id(channel_id):
    """Retrieves the hidden 'Uploads' playlist ID containing every channel video."""
    request = youtube.channels().list(part="contentDetails", id=channel_id)
    response = request.execute()
    return response["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

def get_all_video_ids(playlist_id):
    """Loops through all pages of the uploads playlist to collect every video ID."""
    video_ids = []
    next_page_token = None
    while True:
        request = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=playlist_id,
            maxResults=50,
            pageToken=next_page_token,)
        response = request.execute()
        for item in response["items"]:
            video_ids.append(item["contentDetails"]["videoId"])
        next_page_token = response.get("nextPageToken
        if not next_page_token:
            break
    return video_ids

def get_video_comments(video_id):
    """Fetches all top-level comments and visible replies for a given video ID."""
    comments = []
    next_page_token = None
    while True:
        try:
            request = youtube.commentThreads().list(
                part="snippet,replies",
                videoId=video_id,
                maxResults=100,
                textFormat="plainText",
                pageToken=next_page_token,)
            response = request.execute()
            for item in response["items"]:
                top_comment = item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
                comments.append(top_comment)
                if "replies" in item:
                    for reply in item["replies"]["comments"]:
                        comments.append(reply["snippet"]["textDisplay"])
            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break
        except Exception as e:
            print(f"Skipping video {video_id} (comments disabled or API error): {e}")
            break
    return comments

def analyze_channel():
    """Coordinates fetching videos, scanning comments, and deduplicating matches."""
    print("Fetching channel uploads playlist...")
    uploads_id = get_uploads_playlist_id(CHANNEL_ID)
    video_ids = get_all_video_ids(uploads_id)
    print(f"Found {len(video_ids)} videos. Scanning comments...")"
    patterns = {
        phrase: re.compile(r"\b" + re.escape(phrase) + r"\b", re.IGNORECASE)
        for phrase in TARGET_PHRASES
    }
    phrase_counts = {phrase: 0 for phrase in TARGET_PHRASES}
    unique_matching_comments = 0
    total_comments_scanned = 0
    for idx, video_id in enumerate(video_ids, 1):
        comments = get_video_comments(video_id)
        total_comments_scanned += len(comments)
        for comment in comments:
            matched_this_comment = False
            for phrase, pattern in patterns.items():
                if pattern.search(comment):
                    phrase_counts[phrase] += 1
                    matched_this_comment = True
            if matched_this_comment:
                unique_matching_comments += 1
        if idx % 10 == 0:
            print(f"Processed {idx}/{len(video_ids)} videos...")
    print("\n--- RESULTS ---")
    print(f"Total comments scanned: {total_comments_scanned:,}")
    print("\nIndividual Phrase Breakdown (Raw Matches):")
    for phrase, count in sorted(phrase_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  '{phrase}': {count:,}")
    print(f"\nTotal Unique Requests (Deduplicated): {unique_matching_comments:,}")


# Runs the main function only when the script is executed directly
if __name__ == "__main__":
    analyze_channel()

 ''' Expected Output
  Fetching channel uploads playlist...
  Found 41 videos. Scanning comments...
  Processed 10/41 videos...
  Processed 20/41 videos...
  Processed 30/41 videos...
  Processed 40/41 videos...
  
  --- RESULTS ---
  Total comments scanned: 4,696
  
  Individual Phrase Breakdown (Raw Matches):
    'charlie chaplin': 306
    'legend': 68
    'words': 4
    'classic comedy': 3
    'without laughing ': 1
  
  Total Unique Requests (Deduplicated): 361'''
