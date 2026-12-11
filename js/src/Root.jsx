import React, { Component } from 'react';
import _ from 'lodash';
import SavedSpellbook from './SavedSpellbook';
import SpellAssigner from './SpellAssigner';
import SpellFilterer from './SpellFilterer';
import SpellTextSearch from './SpellTextSearch';
import SpellBooleanEditor from './SpellBooleanEditor';
import SourceSelector from './SourceSelector';
import EditionSwitcher from './EditionSwitcher';
import { getQueryParamByName } from './util';
import { getConfig } from './config';

const STATE_VERSION = 3;
const tabs = {
  1: {
    name: 'Filter and group spells',
    TabComponent: SpellFilterer,
    needs_auth: false,
  },
  2: {
    name: 'Search spells',
    TabComponent: SpellTextSearch,
    needs_auth: false,
  },
  3: {
    name: 'Edit class assignments',
    TabComponent: SpellAssigner,
    needs_auth: true,
  },
  4: {
    name: 'Edit true/false values',
    TabComponent: SpellBooleanEditor,
    needs_auth: true,
  },
  5: {
    name: 'Saved Spellbook',
    TabComponent: SavedSpellbook,
    needs_auth: false,
  },
};

const defaultState = () => ({
  STATE_VERSION,
  spells: [],
  sources: getConfig().defaultSources,
  tabIndex: 1,
  authenticated: false,
  tabState: {},
});

// /5e/ and /5.5e/ share an origin, and so localStorage: key it by edition.
const stateKey = () => `state:${getConfig().edition}`;

// Before there were editions, the 5e app saved its state as 'state'. Read
// that until the visitor's state has been saved under the new key.
const loadState = () => {
  const saved = window.localStorage.getItem(stateKey());
  if (saved === null && getConfig().edition === '5e') {
    return JSON.parse(window.localStorage.getItem('state'));
  }
  return JSON.parse(saved);
};

const saveState = (state) => {
  window.localStorage.setItem(stateKey(), JSON.stringify(_.omit(state, ['spells'])));
};

class Root extends Component {
  constructor(props) {
    super(props);
    const savedState = loadState();
    const newState = (
      savedState && savedState.STATE_VERSION === STATE_VERSION
        ? savedState
        : defaultState()
    );
    this.state = { spells: [], ...this.handleQueryParams(newState) };
  }

  componentDidMount = () => {
    this.fetchAllSpells();
    this.checkAuthentication();
  }

  lsSetState = (state) => {
    saveState(state);
    this.setState(state);
  }

  // A shared link (?spell=<name>) opens the search tab with that query. The
  // search tab may never have been opened before, so its state may not exist.
  handleQueryParams = (state) => {
    const spellName = getQueryParamByName('spell');
    if (!spellName) {
      return state;
    }
    return {
      ...state,
      tabIndex: 2, // search spells
      tabState: {
        ...state.tabState,
        2: {
          searchDesc: false,
          ...state.tabState[2],
          query: spellName,
        },
      },
    };
  }

  handleTabChange = (tabIndex) => () => {
    if (!(tabIndex.toString() in tabs)) {
      return;
    }
    if (tabs[tabIndex].needs_auth && !this.state.authenticated) {
      return;
    }
    this.lsSetState({ ...this.state, tabIndex });
  }

  handleChangeTabState = (tabIndex) => (newState) => {
    this.lsSetState({
      ...this.state,
      tabState: {
        ...this.state.tabState,
        [tabIndex]: newState,
      },
    });
  }

  getCookie = (key) => {
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i += 1) {
        const cookie = _.trim(cookies[i]);
        if (cookie.substring(0, key.length + 1) === (`${key}=`)) {
          return decodeURIComponent(cookie.substring(key.length + 1));
        }
      }
    }
    return null;
  }

  checkAuthentication = () => {
    window.fetch(`${getConfig().apiBase}whoami/`, {
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    }).then((response) => response.json()).then(({ authenticated }) => {
      // Build on the latest state: the spells may have loaded meanwhile.
      this.setState((prevState) => {
        const newState = { ...prevState, authenticated };
        if (!authenticated && tabs[newState.tabIndex].needs_auth) {
          newState.tabIndex = 1;
        }
        saveState(newState);
        return newState;
      });
    });
  }

  handleUpdateSources = (sources) => {
    this.lsSetState({ ...this.state, sources });
  }

  handleUpdateSpell = (id, data) => {
    window.fetch(`${getConfig().apiBase}spells/${id}/`, {
      method: 'PATCH',
      credentials: 'same-origin',
      headers: {
        'X-CSRFToken': this.getCookie(getConfig().csrfCookieName),
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(data),
    }).then((response) => response.json()).then((payload) => {
      const newState = {
        ...this.state,
        spells: this.state.spells.map((spell) => {
          if (spell.id === payload.id) {
            return payload;
          }
          return spell;
        }),
      };
      this.lsSetState(newState);
    }, (error) => {
      // TODO should give user-facing error feedback
       
      console.error('updateSpell caught an error', error);
    });
  }

  fetchAllSpells = () => {
    window.fetch(`${getConfig().apiBase}spells.json`, {
      method: 'GET',
    }).then((response) => response.json()).then((payload) => {
      this.setState((prevState) => ({
        spells: prevState.spells.concat(payload),
      }));
    });
  }

  render = () => {
    const { tabIndex } = this.state;
    const { TabComponent } = tabs[tabIndex];
    const classes = this.props.classes.map((c) => c.name);
    const filteredTabs = this.state.authenticated ? tabs : _.omitBy(tabs, (t) => t.needs_auth);
    return (
      <div>
        <EditionSwitcher />
        {Object.keys(filteredTabs).map((index) => {
          const tab = tabs[index];
          const fontWeight = tabIndex.toString() === index ? 'bold' : 'normal';
          return (
            <button
              type="button"
              onClick={this.handleTabChange(index)}
              key={index}
              className="btn btn-default"
              style={{ fontWeight }}
            >
              {tab.name}
            </button>
          );
        })}
        <button
          type="button"
          style={{ color: 'white', border: 'none', background: 'none' }}
          onClick={this.checkAuthentication}
        >
          .
        </button>

        <SourceSelector
          sources={this.state.sources}
          potentialSources={getConfig().sources}
          updateSources={this.handleUpdateSources}
        />

        {this.state.spells.length === 0 ? <p>Loading spells...</p> : (
          <TabComponent
            spells={this.state.spells}
            classes={classes}
            authenticated={this.state.authenticated}
            updateSpell={this.handleUpdateSpell}
            changeTabState={this.handleChangeTabState(tabIndex)}
            sources={this.state.sources}
            state={this.state.tabState[tabIndex]}
          />
        )}
      </div>
    );
  }
}

export default Root;
