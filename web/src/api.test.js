import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, sessionPath } from './api';

afterEach(() => vi.unstubAllGlobals());

describe('API client', () => {
  it('builds encoded participant paths', () => {
    expect(sessionPath('P 01', 'box_packing')).toBe('/api/participants/P%2001/domains/box_packing');
  });

  it('returns JSON from successful requests', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ domains: ['box_packing'] }) }));
    await expect(api('/api/bootstrap')).resolves.toEqual({ domains: ['box_packing'] });
  });

  it('surfaces API error messages', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 400, json: async () => ({ error: 'Invalid participant ID.' }) }));
    await expect(api('/api/test')).rejects.toThrow('Invalid participant ID.');
  });
});
