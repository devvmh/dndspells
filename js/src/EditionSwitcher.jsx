import React from 'react';
import { getConfig } from './config';
import { getQueryParamByName } from './util';

// Links to the same page in each edition the site offers. A shared spell
// (?spell=<name>) comes along. Hidden while there's only one edition.
const EditionSwitcher = () => {
  const { edition, editions } = getConfig();
  if (editions.length < 2) {
    return null;
  }
  const spell = getQueryParamByName('spell');
  const query = spell ? `?spell=${encodeURIComponent(spell)}` : '';
  return (
    <ul className="nav nav-pills edition-switcher">
      {editions.map(({ slug, label, path }) => (
        <li key={slug} className={slug === edition ? 'active' : ''}>
          <a href={`${path}${query}`} aria-current={slug === edition ? 'page' : undefined}>
            {label}
          </a>
        </li>
      ))}
    </ul>
  );
};

export default EditionSwitcher;
