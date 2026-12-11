// The same spells the Django tests use: see spells/tests/fixtures/README.md.
import fixture from '../../spells/tests/fixtures/spells.json';

export const SPELLS = fixture.spells;
export const CLASSES = fixture.classes.map((name) => ({ name })); // as window.classes
export const spell = (name) => SPELLS.find((s) => s.name === name);
