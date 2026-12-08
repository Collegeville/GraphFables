// GraphFables: a daily precalculus puzzle built around the mistakes people really make.
// Built on FablesCore: this file supplies the settings, the puzzle renderer and the checker.

(function () {
  const LETTERS = ['A', 'B', 'C', 'D'];

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k === 'onclick') node.addEventListener('click', v);
      else if (k === 'disabled') node.disabled = true;
      else node.setAttribute(k, v);
    }
    for (const c of children.flat()) if (c != null && c !== false) node.append(c);
    return node;
  }

  function render(puzzle, area, play) {
    area.append(
      el('p', { class: 'ch-prompt' }, puzzle.prompt),
      el('ul', { class: 'ch-options', 'aria-label': 'Four choices' }, puzzle.choices.map((text, i) => {
        const tried = play.answers.includes(i);
        const reveal = play.done && i === puzzle.answer;
        return el('li', {}, el('button', {
          type: 'button',
          class: ['ch-option', reveal && 'is-answer', tried && !reveal && 'tried'].filter(Boolean).join(' '),
          disabled: play.done || tried,
          'aria-label': `Choice ${LETTERS[i]}: ${text}${reveal ? ', the answer' : tried ? ', already tried' : ''}`,
          onclick: () => play.submit(i),
        }, el('span', { class: 'ch-letter', 'aria-hidden': 'true' }, LETTERS[i]), el('span', { class: 'ch-text' }, text)));
      })));
  }

  Fables.start({
    game: {
      id: 'graphfables',
      name: 'GraphFables',
      tagline: 'Functions, graphs, and the mistakes that bend them',
      icon: 'icons/icon.svg',
      color: '#1e3a8a',
      colorDark: '#93c5fd',
      year: 2026,
      maxAttempts: 2,
      url: 'https://collegeville.github.io/GraphFables/',
      feedbackUrl: 'https://github.com/Collegeville/GraphFables/issues/new?title=Puzzle%20{id}%20({serial})', // problem reports, from every puzzle
      version: window.GRAPHFABLES_BANK.version, // stamped by the publish; none when opened from disk
      conceptLabels: {
        transformations: 'Shifts and reflections',
        functions: 'Functions',
        exponentials: 'Exponentials',
        logarithms: 'Logarithms',
        polynomials: 'Polynomials',
        rates: 'Rates of change',
        mixed: 'Mixed',
      },
      help: `
        <h2>How to play</h2>
        <p>Each day brings one question about functions and their graphs, with four choices. One is right. Each of the other three is exactly what a common mistake gives: shifting the wrong way, taking 1/f for the inverse, adding where exponents multiply.</p>
        <p>You get two tries. Afterwards you see why the right answer is right, which mistake led to each wrong choice, and a one-line moral. Every answer was worked out twice, once by the usual rule and once by a computer algebra system.</p>
        <p>Puzzles use real numbers unless they say otherwise, and √ always means the principal (non-negative) root.</p>
        <p>GraphFables is part of the Fables family of games, which keep people sharp at the skills AI now does quickly, so they can still judge its work.</p>`,
      about: `
        <h2>Why these puzzles</h2>
        <p>GraphFables is a daily puzzle about functions and graphs, the language of precalculus. Each one is built around a mistake that people make all the time, and the wrong choices are exactly what those mistakes produce.</p>
        <h2>Why now</h2>
        <p>AI tools now solve equations and sketch graphs in an instant. Knowing whether a curve should rise or fall, which way a shift goes, or whether an answer even lies in the domain is still a judgment you have to make yourself.</p>
        <h2>What you'll learn</h2>
        <ol>
          <li><strong>Transformations:</strong> inside the function, shifts and stretches go the opposite way.</li>
          <li><strong>Functions:</strong> domains, the order of a composition, and f⁻¹ versus 1/f.</li>
          <li><strong>Exponentials:</strong> repeated growth multiplies; it never adds.</li>
          <li><strong>Logarithms:</strong> a log is an exponent, and the rules follow from that.</li>
          <li><strong>Polynomials:</strong> the leading term rules the ends; the factors give the roots.</li>
          <li><strong>Rates:</strong> change in y over change in x, between the two ends.</li>
        </ol>`,
    },

    bank: window.GRAPHFABLES_BANK,
    render,
    check(puzzle, answer) {
      return answer === puzzle.answer ? { correct: true, mark: 'hit' } : { correct: false, mark: 'miss' };
    },
  });
})();
