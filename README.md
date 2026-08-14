# Robotics Teaching Interface

## Description

This project showcases part of my contribution to a learning-from-demonstration research interface for the Georgia Institute of Technology CORE Robotics Lab. The interface supports a structured teaching workflow in which users define reusable robot skills, demonstrate actions with one or two robotic arms, assign manipulated objects, and organize recorded skills into task recipes.

This implementation focuses on the human-facing robotics workflow — participant and study-visit selection, domain selection, skill definition, bimanual arm controls, demonstration management, pixel-based object assignment, task sequencing, and completion-video review — with an emphasis on interactive frontend engineering and portfolio-ready deployment. The public version preserves the relevant interface and lightweight local backend while excluding private rosbags, LLM experiments, policy-learning code, and unrelated research files.

During my internship with Georgia Tech's School of Interactive Computing, I helped transform a Python-driven robotic-arm manipulation interface into a JavaScript- and React-centered application aligned with Georgia Tech's visual identity and design system. My full-stack contributions included bimanual arm and gripper-control workflows, an integrated video playlist, LLM-assisted pixel-to-object matching, and updates to backend data structures and data management. Because the original research system is covered by an NDA, I rebuilt this portfolio repository independently, preserving its key interface patterns and functionality without including proprietary code, private research data, or restricted implementation details.

## How the System Works

Select the preview below to watch a short demonstration of the robotics teaching workflow.

[![Bimanual robot arms demonstrating the teaching system](docs/readme/how-system-works-preview.png)](https://youtu.be/BJ0YpYETq-0)

[**Watch the system demonstration on YouTube →**](https://youtu.be/BJ0YpYETq-0)

## Link to Live Demo

[https://robotics-interface-w4gq.vercel.app](https://robotics-interface-w4gq.vercel.app)

## Project Repository

[https://github.com/EasonWang66/Robotics_Interface](https://github.com/EasonWang66/Robotics_Interface)

## Original Python Interface

For comparison, the original research interface used a Python-driven desktop UI.

![Original Python robotics teaching interface](docs/readme/old-python-interface.png)

## Live Demo Walkthrough

The public demo uses the prefilled `portfolio_demo` profile and simulated robot actions, so you can explore the complete workflow without entering personal information or connecting to robotics hardware.

1. **Enter the teaching study.** Confirm the locked `portfolio_demo` participant ID, then select **Start demo**.

   ![Participant setup page with the portfolio demo ID](docs/readme/01-participant-setup.png)

2. **Choose a study visit.** Open **Visit 1** for the core define, demonstrate, assign, and review workflow. Visits 2 and 3 preview guided refinement and domain-authoring stages.

   ![Visit selection page with three study stages](docs/readme/02-visit-selection.png)

3. **Open the box-packing domain.** Select **Start teaching** on the available Box Packing card. After reviewing the completion video, the domain remains available for continued exploration.

   ![Box Packing domain selection page](docs/readme/03-domain-selection.png)

4. **Define reusable robot skills.** Review the prefilled **Pick item** skill or add a new name and description. Changes are stored in the browser-local portfolio state.

   ![Skill definition workspace with the Pick item skill](docs/readme/04-skill-definition.png)

5. **Explore bimanual demonstration controls.** Open **Demonstrate** to inspect synchronized and independent arm controls, gripper-closure sliders, skill selection, and recording controls. Commands are safely simulated in the public deployment.

   ![Bimanual robot and demonstration controls](docs/readme/05-bimanual-controls.png)

6. **Assign an object from the demonstration image.** On the bundled demonstration, select **Select from last frame**, then click an object in the image to preview pixel-based assignment without downloading a rosbag.

   ![Pixel-based object selection using the bundled demonstration frame](docs/readme/06-object-selection.png)

7. **Build a task recipe.** Open **Assign to tasks**, add a demonstrated skill to the execution order, associate an object, adjust the step order, and select **Save recipe**.

   ![Task recipe editor with a demonstrated skill in the execution order](docs/readme/07-task-recipe.png)

8. **Review the completion video.** Select **Finish this domain** to open the built-in player. Pause, seek, replay, or close the video; finishing it does not lock the portfolio domain.

   ![Box Packing completion video player](docs/readme/08-completion-video.png)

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
