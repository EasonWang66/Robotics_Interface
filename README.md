# Robotics Teaching Interface

A portfolio-ready web interface for teaching a bimanual robot through demonstration. This project presents the interaction design and preserves the relevant local backend workflows without publishing the research repository's LLM, policy-learning, or private rosbag data.

## Portfolio demo

- Participant ID is prefilled as `portfolio_demo` and cannot be edited.
- Visit and domain workflows remain interactive.
- Left-arm, right-arm, and synchronized controls run in safe simulation mode.
- On the deployed portfolio, skills, demo-to-object mappings, and task recipes are saved in the visitor's browser.
- When using the local Python backend, session data is saved under `Data/Skills_Dataset/`.
- “Select from last frame” uses a bundled demonstration image in place of a large rosbag.
- The Visit 1 completion video is included, replayable, and served as a static CDN asset without locking the domain.

## Run locally

Requirements: Python 3.10+ and Node.js 20+.

```bash
cd web
npm install
npm run build
cd ..
python3 Code/web_backend.py --open
```

Then open `http://127.0.0.1:8765` if it does not open automatically.

For frontend development:

```bash
cd web
npm run dev
```

The Vite development server forwards `/api` requests to the Python server.

## Repository scope

This public version intentionally contains only the React interface, the lightweight local Python API, one task description, and portfolio demonstration media. The Vercel build is self-contained and uses browser storage, so it does not wait for a server before rendering. ROS commands are simulated so visitors can explore the controls safely without robot hardware.
