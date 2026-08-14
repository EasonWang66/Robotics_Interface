import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { api, sessionPath } from './api';
import './styles.css';

const title = value => value.replaceAll('_', ' ').replace(/\b\w/g, letter => letter.toUpperCase());

function Notice({ notice, clear }) {
  if (!notice) return null;
  return <button className={`notice ${notice.type}`} onClick={clear}>{notice.text}<span>×</span></button>;
}

function ParticipantSetup({ onStart }) {
  const participant = 'portfolio_demo';
  return <main className="setup-shell gt-landing">
    <div className="gt-institute-bar"><strong>Georgia Institute of Technology</strong><span>Atlanta, Georgia</span></div>
    <section className="hero-card"><div className="gt-unit">College of Computing</div><h1>School of<br/><em>Interactive Computing</em></h1><div className="gt-lab-name">CORE Robotics Lab</div><p className="hero-description">Human-centered tools for teaching robots through demonstration.</p><div className="setup-form single"><label>Participant ID<input value={participant} readOnly aria-readonly="true"/></label><button className="primary" onClick={() => onStart(participant)}>Start demo <span>→</span></button></div></section>
  </main>;
}

function VisitSelection({ participant, onSelect, onBack }) {
  return <main className="selection-shell"><button className="text-button" onClick={onBack}>← Change participant</button><div className="selection-heading"><div className="eyebrow">Participant {participant}</div><h1>Select a visit</h1><p>Each visit exposes the tools needed for that study stage.</p></div><div className="visit-grid">{[
    [1, 'Teach and review', 'Define, demonstrate, and assign skills. Finish each domain by watching its prepared video.'],
    [2, 'Guided refinement', 'Continue teaching with robot and feedback workflows enabled.'],
    [3, 'Build new domains', 'Teach skills and create or edit domain and task descriptions.'],
  ].map(([visit, name, description]) => <button className="visit-card" key={visit} onClick={() => onSelect(visit)}><span>0{visit}</span><h2>Visit {visit}</h2><strong>{name}</strong><p>{description}</p><b>Open visit →</b></button>)}</div></main>;
}

function DomainSelection({ bootstrap, visit, completed, playingDomain, onTeach, onEdit, onDelete, onCreate, onBack }) {
  return <main className="selection-shell"><button className="text-button" onClick={onBack}>← Back to visits</button><div className="selection-heading"><div className="eyebrow">Visit {visit}</div><h1>Select a domain</h1><p>{visit === 1 ? 'Watch the prepared video whenever you finish teaching. The domain remains available for continued exploration.' : visit === 3 ? 'Teach an existing domain or edit its study definition.' : 'Choose the domain to continue teaching.'}</p></div><div className="domain-grid">{bootstrap.domains.map(domain => {
    const done = false;
    const playing = visit === 1 && playingDomain === domain;
    return <article className={`domain-card ${playing ? 'playing' : ''}`} key={domain}><div className="domain-state">{playing ? 'Video playing' : 'Available'}</div><h2>{title(domain)}</h2><button className="primary" disabled={playing} onClick={() => onTeach(domain)}>{playing ? 'Watching video…' : 'Start teaching'}</button>{visit === 3 && <div className="button-row"><button onClick={() => onEdit(domain)}>Edit definition</button><button className="danger" disabled={bootstrap.protectedDomains.includes(domain)} title={bootstrap.protectedDomains.includes(domain) ? 'Configured study domains are protected' : ''} onClick={() => onDelete(domain)}>Delete</button></div>}</article>;
  })}{visit === 3 && <button className="domain-card add-domain" onClick={onCreate}><span>＋</span><h2>New domain</h2><p>Create its description, objects, and tasks.</p></button>}</div></main>;
}

function SkillsPanel({ context, skills, setSkills, notify }) {
  const [draft, setDraft] = useState({ name: '', description: '' });
  const save = async next => { const saved = await api(`${sessionPath(context.participant, context.domain)}/skills`, { method: 'PUT', body: JSON.stringify({ skills: next }) }); setSkills(saved); notify('Skills saved.'); };
  const add = () => { if (!draft.name.trim()) return; save([...skills, { name: draft.name.trim(), description: draft.description.trim() }]); setDraft({ name: '', description: '' }); };
  return <section className="workspace-grid"><div className="panel intro"><span className="step">01</span><h2>Define skills</h2><p>Break the task into reusable robot actions. Add a short description so each skill remains clear during recording.</p></div><div className="panel grow"><div className="skill-list">{skills.length ? skills.map((skill, index) => <article className="skill-row" key={`${skill.name}-${index}`}><div><strong>{skill.name}</strong><p>{skill.description || 'No description yet.'}</p></div><button className="icon danger" onClick={() => save(skills.filter((_, itemIndex) => itemIndex !== index))}>×</button></article>) : <div className="empty">No skills defined yet.</div>}</div><div className="composer"><input placeholder="Skill name" value={draft.name} onChange={event => setDraft({...draft, name: event.target.value})}/><textarea placeholder="What should the robot do?" value={draft.description} onChange={event => setDraft({...draft, description: event.target.value})}/><button className="primary" onClick={add}>Add skill</button></div></div></section>;
}

function ArmControl({ arm, gripper, send }) {
  const [closure, setClosure] = useState(gripper.open);
  return <section className="arm-control"><div><strong>{arm.label}</strong><small>{arm.robotName}</small></div><div className="button-row"><button onClick={() => send('reset_arm', null, arm.side)}>Reset</button><button onClick={() => send('unlock_arm', null, arm.side)}>Unlock</button><button onClick={() => send('lock_arm', null, arm.side)}>Lock</button></div><label className="range-label"><span>Gripper closure</span><output>{closure}%</output><input type="range" min={gripper.min} max={gripper.max} value={closure} onChange={event => setClosure(Number(event.target.value))} onPointerUp={() => send('gripper', closure, arm.side)}/></label><div className="button-row"><button onClick={() => { setClosure(gripper.open); send('open_gripper', null, arm.side); }}>Open</button><button onClick={() => { setClosure(gripper.closed); send('close_gripper', null, arm.side); }}>Close</button></div></section>;
}

function RobotControls({ bootstrap, notify }) {
  const send = async (action, value, arm = 'both') => { const result = await api('/api/robot/action', { method: 'POST', body: JSON.stringify({ action, value, arm }) }); const target = arm === 'both' ? 'both arms' : `${arm} arm`; notify(`${title(action)} ${result.simulated ? 'simulated for' : 'sent to'} ${target}.`); };
  return <div className="robot-card"><div className="robot-title"><span className={`status-dot ${bootstrap.rosAccessible ? 'live' : ''}`}/><div><strong>{bootstrap.bimanual ? 'Bimanual robot controls' : 'Robot controls'}</strong><small>{bootstrap.bimanual ? 'Left and right arms record together' : bootstrap.robotName}</small></div></div>{bootstrap.bimanual && <div className="both-arms"><span>Both arms</span><div className="button-row"><button onClick={() => send('reset_arm')}>Reset both</button><button onClick={() => send('unlock_arm')}>Unlock both</button><button onClick={() => send('lock_arm')}>Lock both</button></div></div>}<div className={`arm-grid ${bootstrap.bimanual ? '' : 'single'}`}>{bootstrap.arms.map(arm => <ArmControl key={arm.side} arm={arm} gripper={bootstrap.gripper} send={send}/>)}</div></div>;
}

function FinalFramePicker({ context, demo, onSaved, onClose, notify }) {
  const frameUrl = import.meta.env.PROD && !import.meta.env.VITE_API_ROOT
    ? '/assets/portfolio-demo-frame.png'
    : `${sessionPath(context.participant, context.domain)}/demos/${encodeURIComponent(demo)}/final-frame`;
  const select = async event => {
    const image = event.currentTarget;
    const bounds = image.getBoundingClientRect();
    const x = Math.round((event.clientX - bounds.left) * image.naturalWidth / bounds.width);
    const y = Math.round((event.clientY - bounds.top) * image.naturalHeight / bounds.height);
    try {
      const result = await api(`${sessionPath(context.participant, context.domain)}/demos/${encodeURIComponent(demo)}/final-frame-selection`, { method: 'POST', body: JSON.stringify({ x, y }) });
      await onSaved();
      notify(`${title(result.object)} assigned from the final frame.`);
      onClose();
    } catch (error) {
      notify(error.message, 'error');
    }
  };
  return <div className="video-overlay"><section className="frame-picker"><div className="panel-heading"><div><div className="eyebrow">Portfolio demonstration image</div><h2>Select the manipulated object</h2></div><button className="icon" onClick={onClose}>×</button></div><p>Click an object in the demonstration image to preview pixel-based object assignment without downloading a rosbag.</p><img src={frameUrl} onClick={select} onError={() => notify('The portfolio demonstration image could not be loaded.', 'error')} alt="Robot demonstration used for pixel selection"/><small>{demo}</small></section></div>;
}

function DemosPanel({ context, skills, objects, demos, reload, bootstrap, notify }) {
  const [skill, setSkill] = useState(skills[0]?.name || '');
  const [recording, setRecording] = useState(false);
  const [frameDemo, setFrameDemo] = useState(null);
  useEffect(() => { if (!skills.some(item => item.name === skill)) setSkill(skills[0]?.name || ''); }, [skills, skill]);
  const visible = demos.filter(demo => !skill || demo.skill === skill.replaceAll(' ', '_'));
  const start = async () => { await api('/api/recordings/start', { method: 'POST', body: JSON.stringify({...context, skill}) }); setRecording(true); notify('Recording started.'); };
  const stop = async () => { await api('/api/recordings/stop', { method: 'POST', body: JSON.stringify(context) }); setRecording(false); await reload(); notify('Recording saved.'); };
  const map = async (file, object) => { await api(`${sessionPath(context.participant, context.domain)}/demos/${encodeURIComponent(file)}`, { method: 'PUT', body: JSON.stringify({ object }) }); await reload(); };
  const remove = async file => { if (!confirm(`Delete ${file}?`)) return; await api(`${sessionPath(context.participant, context.domain)}/demos/${encodeURIComponent(file)}`, { method: 'DELETE' }); await reload(); notify('Demonstration deleted.'); };
  return <><section className="demo-layout"><div><div className="panel intro"><span className="step">02</span><h2>Demonstrate skills</h2><p>Select a skill, unlock the arm, and record up to three demonstrations.</p></div><RobotControls bootstrap={bootstrap} notify={notify}/></div><div className="panel grow"><label>Selected skill<select value={skill} onChange={event => setSkill(event.target.value)}>{skills.map(item => <option key={item.name}>{item.name}</option>)}</select></label><div className="record-bar"><div className={`record-indicator ${recording ? 'active' : ''}`}/><strong>{recording ? 'Recording in progress' : 'Ready to record'}</strong>{recording ? <button className="danger solid" onClick={stop}>Stop & save</button> : <button className="primary" disabled={!skill} onClick={start}>Start recording</button>}</div><div className="demo-list">{visible.length ? visible.map(demo => <article className="demo-row" key={demo.file}><div><strong>{demo.file}</strong><small>{Math.max(1, Math.round(demo.bytes / 1024))} KB</small></div><button className="frame-button" onClick={() => setFrameDemo(demo.file)}>Select from last frame</button><select value={demo.object} onChange={event => map(demo.file, event.target.value)}><option value="">No object</option>{objects.map(object => <option key={object}>{object}</option>)}</select><button className="icon danger" onClick={() => remove(demo.file)}>×</button></article>) : <div className="empty">No demonstrations for this skill.</div>}</div></div></section>{frameDemo && <FinalFramePicker context={context} demo={frameDemo} onSaved={reload} onClose={() => setFrameDemo(null)} notify={notify}/>}</>;
}

function RecipePanel({ context, tasks, skills, objects, demos, notify }) {
  const [task, setTask] = useState(tasks[0]?.index ?? 0);
  const [recipe, setRecipe] = useState([]);
  useEffect(() => { api(`${sessionPath(context.participant, context.domain)}/tasks/${task}`).then(setRecipe).catch(error => notify(error.message, 'error')); }, [context, task]);
  const eligible = skills.filter(item => demos.some(demo => demo.skill === item.name.replaceAll(' ', '_')));
  const move = (index, delta) => { const next = [...recipe]; const target = index + delta; if (target < 0 || target >= next.length) return; [next[index], next[target]] = [next[target], next[index]]; setRecipe(next); };
  const save = async () => { const saved = await api(`${sessionPath(context.participant, context.domain)}/tasks/${task}`, { method: 'PUT', body: JSON.stringify({ recipe }) }); setRecipe(saved); notify('Recipe saved.'); };
  return <section className="recipe-layout"><div className="panel"><span className="step">03</span><h2>Assign skills</h2><label>Task<select value={task} onChange={event => setTask(Number(event.target.value))}>{tasks.map(item => <option value={item.index} key={item.index}>Task {item.index + 1}: {item.description}</option>)}</select></label><h3>Available skills</h3>{eligible.map(item => <button className="available-skill" key={item.name} onClick={() => setRecipe([...recipe, { skill: item.name, object: '' }])}><span>{item.name}</span><b>+</b></button>)}{!eligible.length && <div className="empty small">Record a demo before assigning skills.</div>}</div><div className="panel grow"><div className="panel-heading"><div><span className="eyebrow">Execution order</span><h2>Task recipe</h2></div><button className="primary" onClick={save}>Save recipe</button></div>{recipe.length ? recipe.map((item, index) => <article className="recipe-row" key={`${item.skill}-${index}`}><span className="order">{String(index + 1).padStart(2, '0')}</span><strong>{item.skill}</strong><select value={item.object} onChange={event => setRecipe(recipe.map((entry, itemIndex) => itemIndex === index ? {...entry, object: event.target.value} : entry))}><option value="">No object</option>{objects.map(object => <option key={object}>{object}</option>)}</select><div><button className="icon" onClick={() => move(index, -1)}>↑</button><button className="icon" onClick={() => move(index, 1)}>↓</button><button className="icon danger" onClick={() => setRecipe(recipe.filter((_, itemIndex) => itemIndex !== index))}>×</button></div></article>) : <div className="empty">Add demonstrated skills to build this recipe.</div>}</div></section>;
}

function DomainEditor({ domain, onSaved, onBack, notify }) {
  const [definition, setDefinition] = useState(null);
  useEffect(() => { api(`/api/domains/${domain}/definition`).then(setDefinition).catch(error => notify(error.message, 'error')); }, [domain]);
  if (!definition) return <div className="loading">Loading domain…</div>;
  const tasks = definition.tasks;
  const save = async () => { const saved = await api(`/api/domains/${domain}/definition`, { method: 'PUT', body: JSON.stringify(definition) }); setDefinition(saved); notify('Domain definition saved.'); onSaved(); };
  return <main className="editor-shell"><button className="text-button" onClick={onBack}>← Back to domains</button><div className="panel editor"><div className="eyebrow">Visit 3 domain editor</div><h1>{title(domain)}</h1><label>Domain description<textarea value={definition.description} onChange={event => setDefinition({...definition, description: event.target.value})}/></label><label>Object types and counts<textarea value={definition.objects} placeholder={'box (3)\ncup (2)'} onChange={event => setDefinition({...definition, objects: event.target.value})}/></label><div className="panel-heading"><h2>Tasks</h2><button onClick={() => setDefinition({...definition, tasks: [...tasks, '']})}>＋ Add task</button></div>{tasks.map((task, index) => <div className="task-editor" key={index}><span>0{index + 1}</span><textarea value={task} onChange={event => setDefinition({...definition, tasks: tasks.map((item, itemIndex) => itemIndex === index ? event.target.value : item)})}/><button className="icon danger" disabled={tasks.length === 1} onClick={() => setDefinition({...definition, tasks: tasks.filter((_, itemIndex) => itemIndex !== index)})}>×</button></div>)}<button className="primary save-definition" onClick={save}>Save domain and tasks</button></div></main>;
}

function VideoPlayer({ domain, participant, onComplete, onClose, notify }) {
  const [complete, setComplete] = useState(false);
  const finish = () => { if (complete) return; setComplete(true); onComplete(domain); };
  return <div className="video-overlay"><section className="video-player"><div className="panel-heading"><div><div className="eyebrow">Visit 1 completion video</div><h2>{title(domain)}</h2></div><button className="icon" onClick={() => onClose(complete)}>×</button></div><video src="/assets/box-packing-completion.MOV" controls autoPlay onEnded={finish}/><p>{complete ? 'Video complete. You may replay it or close this window; the domain stays available.' : 'Watch the video or use the timeline. Finishing it will not lock this portfolio demo.'}</p>{complete && <div className="completion-banner">✓ Video completed</div>}</section></div>;
}

function Workspace({ bootstrap, context, visit, onBack, onFinish, notify }) {
  const [tab, setTab] = useState('skills');
  const [skills, setSkills] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [objects, setObjects] = useState([]);
  const [demos, setDemos] = useState([]);
  const base = sessionPath(context.participant, context.domain);
  useEffect(() => { Promise.all([api(`${base}/skills`), api(`/api/domains/${context.domain}/tasks`), api(`/api/domains/${context.domain}/objects`), api(`${base}/demos`)]).then(([nextSkills, nextTasks, nextObjects, nextDemos]) => { setSkills(nextSkills); setTasks(nextTasks); setObjects(nextObjects); setDemos(nextDemos); }).catch(error => notify(error.message, 'error')); }, [base]);
  const reloadDemos = async () => setDemos(await api(`${base}/demos`));
  return <div className="app-shell"><header><button className="brand" onClick={onBack}><span>GT</span><div><b>CORE Robotics Lab</b><small>School of Interactive Computing · Visit {visit}</small></div></button><div className="session"><span>{context.participant}</span><strong>{title(context.domain)}</strong><button onClick={onBack}>Domains</button>{visit === 1 && <button className="finish-domain" onClick={onFinish}>Finish this domain</button>}</div></header><nav>{[['skills', 'Define skills'], ['demos', 'Demonstrate'], ['recipe', 'Assign to tasks']].map(([key, label], index) => <button className={tab === key ? 'active' : ''} key={key} onClick={() => setTab(key)}><span>0{index + 1}</span>{label}</button>)}</nav><main className="content">{tab === 'skills' && <SkillsPanel context={context} skills={skills} setSkills={setSkills} notify={notify}/>} {tab === 'demos' && <DemosPanel context={context} skills={skills} objects={objects} demos={demos} reload={reloadDemos} bootstrap={bootstrap} notify={notify}/>} {tab === 'recipe' && <RecipePanel context={context} tasks={tasks} skills={skills} objects={objects} demos={demos} notify={notify}/>}</main></div>;
}

function App() {
  const [bootstrap, setBootstrap] = useState(null);
  const [participant, setParticipant] = useState(null);
  const [visit, setVisit] = useState(null);
  const [domain, setDomain] = useState(null);
  const [editing, setEditing] = useState(null);
  const [completed, setCompleted] = useState([]);
  const [videoDomain, setVideoDomain] = useState(null);
  const [notice, setNotice] = useState(null);
  const notify = (text, type = 'success') => setNotice({ text, type });
  const refreshBootstrap = async () => setBootstrap(await api('/api/bootstrap'));
  useEffect(() => { refreshBootstrap().catch(error => notify(error.message, 'error')); }, []);
  const startParticipant = async value => { setParticipant(value); const state = await api(`/api/participants/${encodeURIComponent(value)}/visit-state`); setCompleted(state.completedVisitOneDomains); };
  const finishDomain = async () => {
    if (!confirm('Are you done teaching this domain? Select OK to watch the required completion video.')) return;
    const response = await fetch('/assets/box-packing-completion.MOV', { headers: { Range: 'bytes=0-0' } });
    if (!response.ok) { notify('No completion video was found in this domain’s task-description folder.', 'error'); return; }
    setVideoDomain(domain); setDomain(null);
  };
  const createDomain = async () => { const name = prompt('Enter a new domain name:'); if (!name) return; const created = await api('/api/domains', { method: 'POST', body: JSON.stringify({ name }) }); await refreshBootstrap(); setEditing(created.domain); };
  const deleteDomain = async value => { if (!confirm(`Delete ${title(value)} and its task descriptions?`)) return; await api(`/api/domains/${value}`, { method: 'DELETE' }); await refreshBootstrap(); notify('Domain deleted.'); };
  if (!bootstrap) return <div className="loading">Connecting to the robot interface…</div>;
  let screen;
  if (!participant) screen = <ParticipantSetup onStart={value => startParticipant(value).catch(error => notify(error.message, 'error'))}/>;
  else if (!visit) screen = <VisitSelection participant={participant} onSelect={setVisit} onBack={() => setParticipant(null)}/>;
  else if (editing) screen = <DomainEditor domain={editing} onSaved={refreshBootstrap} onBack={() => setEditing(null)} notify={notify}/>;
  else if (!domain) screen = <DomainSelection bootstrap={bootstrap} visit={visit} completed={completed} playingDomain={videoDomain} onTeach={setDomain} onEdit={setEditing} onDelete={value => deleteDomain(value).catch(error => notify(error.message, 'error'))} onCreate={() => createDomain().catch(error => notify(error.message, 'error'))} onBack={() => setVisit(null)}/>;
  else screen = <Workspace bootstrap={bootstrap} context={{ participant, domain }} visit={visit} onBack={() => setDomain(null)} onFinish={() => finishDomain().catch(error => notify(error.message, 'error'))} notify={notify}/>;
  return <><Notice notice={notice} clear={() => setNotice(null)}/>{screen}{videoDomain && <VideoPlayer domain={videoDomain} participant={participant} notify={notify} onComplete={value => setCompleted(previous => [...new Set([...previous, value])])} onClose={() => setVideoDomain(null)}/>}</>;
}

createRoot(document.getElementById('root')).render(<React.StrictMode><App/></React.StrictMode>);
