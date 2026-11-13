// peter-app: what Undo may keep, and how a save is written and checked before it is loaded.
import source from '../data/content.json';
import catalog from '../data/chapters-content.json';
import { actingPlayer, assertChapterState, edition, type State } from './chapters';

export const UNDO_LIMIT = 10;

// FNV-1a over the card content, so a save made before the designers changed the cards is recognised.
function fnv1a(text: string) {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 0x01000193) >>> 0;
  return h.toString(16).padStart(8, '0');
}
export const CONTENT_HASH = fnv1a(JSON.stringify([source, catalog]));

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

/** True when going from `before` to `after` showed something that was hidden: a draw, a shuffle, a reveal. */
export function revealsHidden(before: State, after: State) {
  return (
    !same(before.rng, after.rng) ||
    !same(before.deck, after.deck) ||
    !same(before.stack, after.stack) ||
    !same(before.marks, after.marks) ||
    !same(before.characters, after.characters) ||
    after.players.some((pl, i) => pl.hand.some((c) => !before.players[i].hand.some((d) => d.id === c.id)))
  );
}

/**
 * The Undo list after `actor` moves from `before` to `after`. Undo only steps back through the acting
 * human's own moves in the current turn, and never past a move that drew or revealed a card: otherwise a
 * player could undo, see what came, and choose differently, or step back into another player's turn and
 * see their hand. A bot's move, a hand-over to another player or a reveal clears it.
 */
export function nextHistory(history: State[], before: State, after: State, actor: number): State[] {
  if (before.players[actor].bot) return [];
  if (actingPlayer(after) !== actor || after.winner !== null) return [];
  if (revealsHidden(before, after)) return [];
  const mine = history.filter((h) => actingPlayer(h) === actor);
  return [...mine, before].slice(-UNDO_LIMIT);
}

export function serializeSave(game: State, history: State[]) {
  return JSON.stringify({ game, history, content: CONTENT_HASH });
}

function checkShape(g: any) {
  const isArr = Array.isArray;
  if (!g || typeof g !== 'object') throw Error('The save has no game in it.');
  if (g.edition !== edition) throw Error('This save belongs to another rules edition.');
  if (
    !isArr(g.players) ||
    g.players.length < 2 ||
    g.players.length > 4 ||
    !isArr(g.books) ||
    !isArr(g.deck) ||
    !isArr(g.discard) ||
    !isArr(g.stack) ||
    !isArr(g.marks) ||
    !isArr(g.characters) ||
    !isArr(g.jobs) ||
    !isArr(g.log) ||
    !g.rng ||
    typeof g.active !== 'number' ||
    g.players.some(
      (p: any) =>
        !p ||
        typeof p.ink !== 'number' ||
        typeof p.supply !== 'number' ||
        !isArr(p.hand) ||
        !isArr(p.figures) ||
        !isArr(p.marks) ||
        !isArr(p.ongoing) ||
        !isArr(p.books),
    )
  )
    throw Error('The save is damaged: parts of the game are missing.');
  const { twists, subplots } = source.redesign;
  const cards = [...g.deck, ...g.discard, ...g.players.flatMap((p: any) => p.hand)];
  if (
    cards.some(
      (c: any) =>
        !c ||
        !Number.isInteger(c.design) ||
        !(c.kind === 'twist' ? twists[c.design] : c.kind === 'subplot' ? subplots[c.design] : null),
    )
  )
    throw Error('The save is damaged: a card is not one this version knows.');
  assertChapterState(g as State);
}

/** Parse and check a save. Throws a message fit to show the player. */
export function parseSave(text: string): { game: State; history: State[] } {
  let data: any;
  try {
    data = JSON.parse(text);
  } catch {
    throw Error('This file is not a saved game.');
  }
  if (!data || typeof data !== 'object' || !data.game) throw Error('There is no saved story here.');
  if (data.content !== undefined && data.content !== CONTENT_HASH)
    throw Error(
      'This story was saved before the designers changed the cards, so it cannot be continued in this version.',
    );
  checkShape(data.game);
  const game = data.game as State;
  const actor = actingPlayer(game);
  let history: State[] = [];
  try {
    if (Array.isArray(data.history))
      history = data.history.slice(-UNDO_LIMIT).filter((h: any) => {
        checkShape(h);
        return actingPlayer(h) === actor && !game.players[actor].bot;
      });
  } catch {
    history = []; // a damaged Undo list is dropped; the game itself is fine
  }
  return { game, history };
}
