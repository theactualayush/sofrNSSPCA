import snscrape.modules.twitter as sntwitter
import pandas as pd

# List of accounts you want to scrape
usernames = ["ScottSkyrm", "Alexandra_Harris"]

# How many tweets you want to pull per account (set to None for full history, but can be very large)
MAX_TWEETS = 2000  

for user in usernames:
    print(f"Fetching tweets for {user} ...")
    tweets = []

    # Scraper
    for i, tweet in enumerate(sntwitter.TwitterUserScraper(user).get_items()):
        if MAX_TWEETS and i >= MAX_TWEETS:
            break
        tweets.append([
            tweet.date,
            tweet.content,
            tweet.url,
            tweet.likeCount,
            tweet.retweetCount,
            tweet.replyCount
        ])

    # Save to CSV
    df = pd.DataFrame(tweets, columns=["date", "content", "url", "likes", "retweets", "replies"])
    df.to_csv(f"{user}_tweets.csv", index=False, encoding="utf-8-sig")
    print(f"Saved {len(df)} tweets to {user}_tweets.csv")

print("✅ All done!")
