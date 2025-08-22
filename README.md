# 🎉 Discord Giveaway Bot

A simple yet powerful Discord bot for managing giveaways in your server. Built with Python and discord.py, this bot makes hosting giveaways easy and fun!

## ✨ Features

- **Easy Giveaway Creation** - Start giveaways with simple slash commands
- **Interactive Buttons** - Users can join with a click of a button
- **Real-time Updates** - Entry counts update instantly
- **Multiple Winners** - Support for multiple winners per giveaway
- **DM Notifications** - Optional winner notifications via DM
- **Admin Controls** - End giveaways early, reroll winners
- **List Active Giveaways** - See all running giveaways at once
- **Secure & Safe** - Permission checks and rate limiting built-in

## 🚀 Commands

### Main Commands
- `/giveaway start` - Create a new giveaway
- `/giveaway end` - End a giveaway early
- `/giveaway list` - Show all active giveaways
- `/giveaway reroll` - Pick new winners
- `/giveaway notify` - Toggle DM notifications
- `/giveaway ping` - Check if bot is online
- `/giveaway invite` - Get bot invite link

### Interactive Elements
- 🎉 **Enter Giveaway** button - Join the giveaway
- 👥 **View Participants** button - See who joined

## 🛠️ Setup

1. **Install Python 3.8+**
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure the bot:**
   - Edit `config.json` with your bot token
   - Add your user ID to the owners array

4. **Run the bot:**
   ```bash
   python main.py
   ```

## 📁 File Structure

```
Giveaway Bot/
├── main.py              # Bot startup and configuration
├── config.json          # Bot token and settings
├── requirements.txt     # Python dependencies
├── README.md           # Project documentation
├── cogs/
│   └── giveaway.py      # Main giveaway commands
├── helpers/
│   └── lister.py        # Pagination utilities
└── database/
    └── giveaway.json    # Giveaway data storage
```

## ⚙️ Configuration

### config.json
```json
{
    "token": "YOUR_BOT_TOKEN_HERE",
    "owners": [123456789012345678]
}
```

### Required Bot Permissions
- Send Messages
- Use Slash Commands
- Embed Links
- Use External Emojis
- Manage Messages

## 🎮 Usage Examples

### Creating a Giveaway
```
/giveaway start duration:1h winners:3 prize:Gaming Setup
```

### Ending Early
```
/giveaway end message_id:1234567890
```

### Checking Active Giveaways
```
/giveaway list
```

## 🔧 Technical Details

- **Language:** Python 3.8+
- **Library:** discord.py
- **Database:** JSON file storage
- **Architecture:** Cog-based command organization
- **Features:** Slash commands, persistent views, automatic timing

## 📝 Notes

- Giveaways are server-specific
- Maximum 10 active giveaways per server
- Entry counts update in real-time
- Winners are picked randomly
- Bot restarts automatically on errors

---