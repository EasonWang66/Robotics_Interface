const API_ROOT = import.meta.env.VITE_API_ROOT || '';
const STATIC_PORTFOLIO = import.meta.env.PROD && !API_ROOT;
const STORAGE_KEY = 'robotics-interface-portfolio-v1';

const initialState = () => ({
  domains: ['box_packing'],
  definitions: {
    box_packing: {
      domain: 'box_packing',
      description: 'Teach two robot arms to place items into the appropriate containers.',
      objects: 'sand\nlime\nminiature\nmixing bin',
      tasks: ['Pick an item and place it into the correct container.'],
    },
  },
  skills: {
    box_packing: [{ name: 'Pick item', description: 'Pick up an item and move it to a container.' }],
  },
  demos: {
    box_packing: [{ file: 'Pick_item_demo_portfolio', skill: 'Pick_item', object: '', bytes: 0 }],
  },
  recipes: {},
  completedVisitOneDomains: [],
  recording: null,
});

function readState() {
  try {
    return { ...initialState(), ...JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}') };
  } catch {
    return initialState();
  }
}

function saveState(state) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  return state;
}

const decodeParts = path => path.split('?')[0].split('/').filter(Boolean).map(decodeURIComponent);
const bodyOf = options => options.body ? JSON.parse(options.body) : {};
const normalizedDomain = value => value.trim().toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');

export function portfolioApi(path, options = {}) {
  const method = options.method || 'GET';
  const parts = decodeParts(path);
  const body = bodyOf(options);
  const state = readState();

  if (path === '/api/bootstrap') return {
    domains: state.domains,
    protectedDomains: ['box_packing'],
    rosAccessible: false,
    robotName: 'portfolio_robot',
    bimanual: true,
    arms: [
      { side: 'left', label: 'Left Arm', robotName: 'portfolio_left_arm' },
      { side: 'right', label: 'Right Arm', robotName: 'portfolio_right_arm' },
    ],
    gripper: { min: 10, max: 90, open: 45, closed: 85 },
  };

  if (parts[1] === 'participants' && parts[3] === 'visit-state') {
    if (method === 'PUT' && body.domain && !state.completedVisitOneDomains.includes(body.domain)) {
      state.completedVisitOneDomains.push(body.domain);
      saveState(state);
    }
    return { completedVisitOneDomains: state.completedVisitOneDomains };
  }

  if (parts[1] === 'participants' && parts[3] === 'domains') {
    const domain = parts[4];
    if (parts[5] === 'skills') {
      if (method === 'PUT') {
        state.skills[domain] = body.skills || [];
        const existing = state.demos[domain] || [];
        state.demos[domain] = state.skills[domain].map(skill => {
          const key = skill.name.replaceAll(' ', '_');
          return existing.find(demo => demo.skill === key) || { file: `${key}_demo_portfolio`, skill: key, object: '', bytes: 0 };
        });
        saveState(state);
      }
      return state.skills[domain] || [];
    }
    if (parts[5] === 'demos') {
      const demoName = parts[6];
      if (!demoName) return state.demos[domain] || [];
      const demos = state.demos[domain] || [];
      const index = demos.findIndex(demo => demo.file === demoName);
      if (parts[7] === 'final-frame-selection') {
        const labels = ['sand_0', 'lime_0', 'miniature_0', 'mixing_bin_0'];
        const object = labels[Math.min(labels.length - 1, Math.max(0, Math.floor(Number(body.x || 0) * labels.length / 642)))];
        if (index >= 0) demos[index].object = object;
        saveState(state);
        return { object };
      }
      if (method === 'DELETE') state.demos[domain] = demos.filter(demo => demo.file !== demoName);
      if (method === 'PUT' && index >= 0) demos[index].object = body.object || '';
      saveState(state);
      return { ok: true };
    }
    if (parts[5] === 'tasks') {
      const key = `${domain}:${parts[6]}`;
      if (method === 'PUT') state.recipes[key] = body.recipe || [];
      saveState(state);
      return state.recipes[key] || [];
    }
  }

  if (parts[1] === 'domains') {
    const domain = parts[2];
    if (!domain && method === 'POST') {
      const created = normalizedDomain(body.name || '');
      if (!created) throw new Error('Enter a domain name.');
      if (!state.domains.includes(created)) state.domains.push(created);
      state.definitions[created] = { domain: created, description: '', objects: '', tasks: [''] };
      state.skills[created] = [];
      state.demos[created] = [];
      saveState(state);
      return state.definitions[created];
    }
    if (method === 'DELETE') {
      state.domains = state.domains.filter(item => item !== domain);
      delete state.definitions[domain];
      saveState(state);
      return { ok: true };
    }
    if (parts[3] === 'tasks') return (state.definitions[domain]?.tasks || []).map((description, index) => ({ index, description }));
    if (parts[3] === 'objects') return (state.definitions[domain]?.objects || '').split('\n').filter(Boolean).map(value => `${value.trim().replaceAll(' ', '_')}_0`);
    if (parts[3] === 'definition') {
      if (method === 'PUT') {
        state.definitions[domain] = { ...body, domain };
        saveState(state);
      }
      return state.definitions[domain];
    }
  }

  if (path === '/api/robot/action') return { simulated: true, ...body };
  if (path === '/api/recordings/start') {
    state.recording = body;
    saveState(state);
    return { recording: true, simulated: true };
  }
  if (path === '/api/recordings/stop') {
    state.recording = null;
    saveState(state);
    return { recording: false, simulated: true };
  }
  throw new Error(`Unsupported portfolio action: ${method} ${path}`);
}

export async function api(path, options = {}) {
  if (STATIC_PORTFOLIO) return portfolioApi(path, options);
  const response = await fetch(`${API_ROOT}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `Request failed (${response.status})`);
  return payload;
}

export const sessionPath = (participant, domain) =>
  `/api/participants/${encodeURIComponent(participant)}/domains/${encodeURIComponent(domain)}`;
