import React from 'react';
import { createRoot } from 'react-dom/client';
import Root from './Root';
import { getConfig } from './config';

createRoot(document.getElementById('root')).render(<Root classes={getConfig().classes} />);
