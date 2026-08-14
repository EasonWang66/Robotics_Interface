# Robotics Teaching Interface

## Description

This project showcases part of my contribution to a learning-from-demonstration research interface for the Georgia Institute of Technology CORE Robotics Lab. The interface supports a structured teaching workflow in which users define reusable robot skills, demonstrate actions with one or two robotic arms, assign manipulated objects, and organize recorded skills into task recipes.

This implementation focuses on the human-facing robotics workflow — participant and study-visit selection, domain selection, skill definition, bimanual arm controls, demonstration management, pixel-based object assignment, task sequencing, and completion-video review — with an emphasis on interactive frontend engineering and portfolio-ready deployment. The public version preserves the relevant interface and lightweight local backend while excluding private rosbags, LLM experiments, policy-learning code, and unrelated research files.

## Link to Live Demo

[https://robotics-interface-w4gq.vercel.app](https://robotics-interface-w4gq.vercel.app)

## Project Repository

[https://github.com/EasonWang66/Robotics_Interface](https://github.com/EasonWang66/Robotics_Interface)

## Live Demo Walkthrough

1. **Enter the teaching study.** The participant ID is prefilled as `portfolio_demo` and locked for public visitors. Select **Start demo** to continue without entering personal information.

   Participant setup page

2. **Choose a study visit.** Select Visit 1, Visit 2, or Visit 3 to preview the interfaces and features available during different stages of the teaching study.

   Visit selection page

3. **Open the box-packing domain.** Select the available box-packing domain to enter the teaching workspace. The domain remains available after the completion video so visitors can continue exploring.

   Domain selection page

4. **Define and review robot skills.** Add a skill name and description, review the prefilled portfolio skill, or remove skills to see how the teaching workflow updates its demonstrations.

   Skill definition workspace

5. **Explore bimanual demonstration controls.** Open the Demonstrate tab to preview left-arm, right-arm, and synchronized controls. Robot and gripper commands are safely simulated in the public deployment.

   Bimanual robot control workspace

6. **Select an object from the demonstration image.** Choose **Select from last frame**, then click the bundled robot demonstration image to preview pixel-based object assignment without downloading a rosbag.

   Pixel-based object assignment

7. **Build a task recipe.** Open the Assign to Tasks tab, add demonstrated skills to the execution order, select associated objects, rearrange steps, and save the recipe.

   Task recipe editor

8. **Review the domain completion video.** Return to the workspace and select **Finish this domain**. The built-in player supports pausing, resuming, seeking, and replaying; completing the video does not lock the portfolio domain.

   Domain completion video

## Tools and Technologies Used

- **React** — component-based participant, visit, domain, skill, demonstration, robot-control, recipe, and video interfaces
- **JavaScript** — frontend interaction logic, simulated portfolio data layer, and browser-based state management
- **Vite** — frontend development server, testing integration, and production build tooling
- **Python** — lightweight local API for filesystem workflows, task descriptions, demonstration metadata, recipes, and simulated robot commands
- **HTML5 Video** — built-in completion-video playback, timeline seeking, pausing, resuming, and replay
- **Browser Local Storage** — persistent portfolio-demo state without requiring a public database or robotics server
- **CSS3** — Georgia Tech-inspired visual system, responsive layouts, robot controls, modal players, and interaction states
- **Vitest** — frontend API and standalone portfolio-data tests
- **Python unittest** — backend service, bimanual controls, file-safety, media, and task-workflow tests
- **Git and GitHub** — version control and public project documentation
- **Vercel** — static production hosting and continuous deployment

## Pages

- `/` — Participant setup page with the locked `portfolio_demo` identifier
- **Visit selection state** — Visit 1, Visit 2, and Visit 3 workflow entry points
- **Domain selection state** — available teaching domains and visit-specific controls
- **Teaching workspace state** — skill definition, demonstration management, bimanual controls, and task-recipe assignment
- **Domain editor state** — Visit 3 domain description, object, and task editing
- **Media overlays** — pixel-selection image and domain completion-video player

The current portfolio MVP is implemented as a single-page React application. Its production build uses a browser-local portfolio data adapter so the interface behaves as an interactive product without waiting for ROS hardware or a public Python service. The local version can instead connect to `Code/web_backend.py` for filesystem-backed behavior.

## Core Interface Features

- **Portfolio entry flow** — prefilled, locked participant ID allows visitors to begin immediately
- **Three-visit study structure** — separate visit entry points represent different stages of the robotics study
- **Domain workflow** — domain selection, teaching workspace navigation, and completion-video review
- **Skill definition** — reusable robot-skill names and descriptions with editable browser state
- **Bimanual robot controls** — independent left/right arm controls plus synchronized reset, lock, and unlock actions
- **Gripper controls** — open, close, and adjustable closure controls for each robotic arm
- **Demonstration management** — simulated recording workflow, demonstration list, object mapping, and deletion
- **Pixel-based assignment** — bundled robot image replaces the private rosbag while preserving the click-to-object interaction
- **Task recipe editor** — demonstrated skills can be assigned to objects, reordered, removed, and saved
- **Built-in video player** — completion video supports native playback controls, seeking, replaying, and completion feedback
- **Safe public simulation** — production robot actions are simulated and cannot send commands to physical hardware

## Responsive and Interaction Strategy

Built as a desktop-first robotics workspace with responsive behavior for smaller screens:

- **Structured study flow** — each screen presents one primary decision before moving into the teaching workspace
- **Responsive grids** — visit cards, domain cards, workspace panels, and arm controls adapt to available width
- **Persistent workspace navigation** — teaching stages remain visible while users define skills, demonstrate actions, and build recipes
- **Direct manipulation** — range controls, object-image clicks, sortable recipe actions, and video seeking provide immediate feedback
- **Modal media workflows** — object assignment and video review stay focused without losing the current study context
- **Accessible status communication** — labels, disabled states, notices, and explicit simulated-robot feedback explain the result of each action

## Getting Started

Requirements: Node.js 20+ and Python 3.10+ for the optional local backend.

Install frontend dependencies:

```bash
cd web
npm install
```

Build the self-contained portfolio version:

```bash
npm run build
```

Run the built interface with the local Python server:

```bash
cd ..
python3 Code/web_backend.py --open --no-ros
```

For frontend development, run the Python backend and Vite in separate terminals:

```bash
# Terminal 1, from the repository root
python3 Code/web_backend.py --no-browser --no-ros

# Terminal 2
cd web
npm run dev
```

Run checks:

```bash
cd web
npm test
npm run build

cd ..
PYTHONPATH=Code python3 -m unittest Code/test_web_backend.py -v
```

## Project Structure

```text
Robotics_Interface/
  README.md                         Portfolio description and local setup
  vercel.json                       Vite deployment and SPA routing configuration
  Code/
    web_backend.py                  Local HTTP API, data workflows, and robot simulation
    test_web_backend.py             Backend service and workflow tests
  Data/
    Portfolio_Demo/
      final-frame.png               Source image for portfolio pixel selection
    Task_Descriptions/
      enabled_domains.json          Domains displayed by the local backend
      box_packing/
        domain_knowledge.txt        Box-packing domain description
        objects.txt                 Objects available for assignment
        task0/
          task_desc.txt             Default task description
  web/
    index.html                      Vite entry point
    package.json                    Frontend scripts and dependencies
    package-lock.json               Locked dependency tree
    vite.config.js                  Vite, Vitest, and local API proxy configuration
    public/
      assets/
        gt-robotics-hero.png        Landing-page robot artwork
        portfolio-demo-frame.png    Public pixel-selection image
        box-packing-completion.MOV  Public completion video
    src/
      main.jsx                      React screens and teaching-workflow components
      styles.css                    Georgia Tech-inspired interface styling
      api.js                        Local API client and production portfolio adapter
      api.test.js                   Frontend data-layer tests
```
