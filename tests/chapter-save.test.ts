// peter-app: Undo must never show hidden cards or cross players; saves round-trip and bad ones are refused;
// playerView hands out only an allowlist, by copy.
import { describe, it, expect } from 'vitest';
import { newGame, applyAction, actingPlayer, playerView, type State } from '../src/game/chapters';
import { settleFlow, flowChoices, applyFlow } from '../src/game/chapterFlow';
import { chooseChapterAction } from '../src/game/chapterBot';
import {
  nextHistory,
  revealsHidden,
  parseSave,
  serializeSave,
  CONTENT_HASH,
  UNDO_LIMIT,
} from '../src/game/chapterSave';

const pick = (s: State) => {
  const a = flowChoices(s);
  return (
    a.find((x) => x.key === 'accept-layout') ??
    a.find((x) => x.key.startsWith('place:')) ??
    a.find((x) => x.key.startsWith('move:')) ??
    a.find((x) => x.key.startsWith('card:')) ??
    a.find((x) => x.key === 'end') ??
    a[0]
  ).key;
};

describe('Undo', () => {
  it('in a two-human game never steps into another turn or back past a draw', () => {
    let s = settleFlow(newGame(['A', 'B'], 23, [false, false]));
    let history: State[] = [],
      longest = 0;
    for (let i = 0; i < 3000 && s.winner === null; i++) {
      const actor = actingPlayer(s);
      const next = applyFlow(s, pick(s));
      history = nextHistory(history, s, next, actor);
      s = next;
      longest = Math.max(longest, history.length);
      expect(history.length).toBeLessThanOrEqual(UNDO_LIMIT);
      for (const h of history) {
        expect(actingPlayer(h)).toBe(actingPlayer(s));
        expect(revealsHidden(h, s)).toBe(false);
      }
    }
    expect(s.winner).not.toBe(null);
    expect(longest).toBeGreaterThan(0); // Undo still works for ordinary moves
  });
  it('is cleared by a bot move', () => {
    let s = settleFlow(newGame(['Human', 'Bot'], 5, [false, true]));
    for (let i = 0; i < 500 && !s.players[actingPlayer(s)].bot; i++) s = applyFlow(s, pick(s));
    const bot = actingPlayer(s);
    expect(s.players[bot].bot).toBe(true);
    const next = settleFlow(applyAction(s, chooseChapterAction(playerView(s, bot))!));
    expect(nextHistory([s], s, next, bot)).toEqual([]);
  });
  it('a draw or shuffle counts as hidden information', () => {
    const s = newGame(['A', 'B'], 9, [false, false]);
    const t = structuredClone(s);
    t.players[0].hand.push(t.deck.pop()!);
    expect(revealsHidden(s, t)).toBe(true);
    const u = structuredClone(s);
    u.rng = { ...u.rng, ...{ s: [1, 2, 3, 4] } } as any;
    expect(revealsHidden(s, u)).toBe(true);
    expect(revealsHidden(s, structuredClone(s))).toBe(false);
  });
});

describe('saves', () => {
  const game = () => settleFlow(newGame(['A', 'B', 'C'], 31, [false, true, false]));
  it('round-trip with the Undo list', () => {
    const s = game();
    const loaded = parseSave(serializeSave(s, [s]));
    expect(loaded.game).toEqual(JSON.parse(JSON.stringify(s)));
    expect(loaded.history).toHaveLength(1);
    expect(JSON.parse(serializeSave(s, [])).content).toBe(CONTENT_HASH);
  });
  it('made before a card change are refused with a clear message', () => {
    const text = JSON.stringify({ game: game(), history: [], content: 'deadbeef' });
    expect(() => parseSave(text)).toThrow(/designers changed the cards/);
  });
  it('from before content hashes still load when they check out', () => {
    expect(parseSave(JSON.stringify({ game: game() })).game.edition).toBe('chapters-sheet-1');
  });
  it('that are damaged or foreign are refused', () => {
    expect(() => parseSave('not json')).toThrow(/not a saved game/);
    expect(() => parseSave('{}')).toThrow(/no saved story/);
    expect(() => parseSave(JSON.stringify({ game: { ...game(), edition: 'v0' } }))).toThrow(/another rules edition/);
    const noPlayers: any = game();
    delete noPlayers.players;
    expect(() => parseSave(JSON.stringify({ game: noPlayers }))).toThrow(/damaged/);
    const badCard = game();
    badCard.deck[0].design = 999;
    expect(() => parseSave(JSON.stringify({ game: badCard }))).toThrow(/card is not one/);
    const badInk = game();
    badInk.players[0].ink = -3;
    expect(() => parseSave(JSON.stringify({ game: badInk }))).toThrow(/Invalid ink/);
  });
  it("drop an Undo list that belongs to another player's turn", () => {
    const s = game();
    const other = structuredClone(s);
    other.active = (s.active + 1) % 3;
    other.jobs = [];
    expect(parseSave(serializeSave(s, [other])).history).toEqual([]);
  });
});

describe('playerView', () => {
  it('lists exactly the public fields and copies them', () => {
    const s = settleFlow(newGame(['A', 'B'], 11, [false, false]));
    const v = playerView(s, 0);
    expect(Object.keys(v.players[1]).sort()).toEqual(
      ['bot', 'books', 'chapter', 'figures', 'hand', 'handCount', 'ink', 'marks', 'name', 'ongoing', 'supply'].sort(),
    );
    expect(v.players[1].hand).toEqual([]);
    expect(v.players[1].handCount).toBe(s.players[1].hand.length);
    expect(v).not.toHaveProperty('deck');
    expect(v).not.toHaveProperty('rng');
    const before = structuredClone(s);
    v.books[0].q += 5;
    v.log.push('x');
    v.players[0].figures[0].page = -1;
    v.players[0].hand.pop();
    expect(s).toEqual(before);
  });
});
