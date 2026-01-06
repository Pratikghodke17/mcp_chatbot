# Catalog Chatbot - Angular UI

A modern Angular frontend for the Catalog Chatbot API.

## Features

- 🎨 Modern, responsive UI design
- 💬 Real-time chat interface
- 🔄 Connection status indicator
- ⚡ Fast and lightweight
- 📱 Mobile-friendly design

## Prerequisites

- Node.js (v16 or higher)
- npm (v7 or higher)
- Angular CLI (will be installed as a dev dependency)

## Installation

1. Navigate to the angular-ui directory:
```bash
cd angular-ui
```

2. Install dependencies:
```bash
npm install
```

## Configuration

The Angular app connects to the Flask API by default at `http://localhost:5000`. 

To change the API URL, you can:
- Set it in the browser console: `window.CHATBOT_API_URL = 'http://your-api-url:port'`
- Or modify `src/app/services/chatbot.service.ts` directly

## Development

Start the development server:
```bash
npm start
```

The app will be available at `http://localhost:4200`

## Building for Production

Build the production version:
```bash
npm run build
```

The built files will be in the `dist/chatbot-ui` directory.

## Usage

1. Make sure the Flask API server is running (see main project README)
2. Start the Angular development server: `npm start`
3. Open your browser to `http://localhost:4200`
4. Start chatting!

## Example Queries

- "list all chargeplan"
- "show me all mapping tables"
- "get chargelogic"
- "search for chargeplan ABC123"

## Project Structure

```
angular-ui/
├── src/
│   ├── app/
│   │   ├── components/
│   │   │   └── chat/
│   │   │       ├── chat.component.ts
│   │   │       ├── chat.component.html
│   │   │       └── chat.component.css
│   │   ├── services/
│   │   │   └── chatbot.service.ts
│   │   ├── app.module.ts
│   │   ├── app.component.ts
│   │   └── app-routing.module.ts
│   ├── index.html
│   ├── main.ts
│   └── styles.css
├── package.json
├── angular.json
├── tsconfig.json
└── README.md
```

## Troubleshooting

### Cannot connect to API
- Make sure the Flask API is running on the configured port (default: 5000)
- Check CORS settings in `chatbot_api.py`
- Verify the API URL in the service

### Build errors
- Make sure all dependencies are installed: `npm install`
- Check Node.js version: `node --version` (should be v16+)
- Clear node_modules and reinstall: `rm -rf node_modules && npm install`

## License

Same as the main project.

