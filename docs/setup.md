# Google Cloud OAuth Setup Guide (Free, ~5 Minutes)

Google Cloud's Gmail API is **free** for personal use and does not require a billing card.

1. Go to the [Google Cloud Console](https://console.cloud.google.com/) and create a new project (for example, `inbox-purge-personal`).
2. Navigate to **APIs & Services → Library**, search for **Gmail API**, and click **Enable**.
3. Navigate to **APIs & Services → OAuth consent screen**:
   - Select **External** and click **Create**.
   - Enter an app name (`InboxPurge Local`) and your email address.
   - Under **Scopes**, add `https://www.googleapis.com/auth/gmail.modify`.
   - Under **Test users**, add **your own Gmail address** (keeping the app in *Testing* mode avoids Google app verification).
4. Navigate to **APIs & Services → Credentials → Create Credentials → OAuth client ID**:
   - Application type: **Desktop app**.
   - Click **Create**, then click **Download JSON**.
5. Save the downloaded file as:
   ```text
   ~/.config/inbox-purge/credentials.json
   ```
6. Run `inbox-purge auth` to sign in via your browser.
