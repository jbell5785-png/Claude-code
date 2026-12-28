import React from 'react';
import {Plate, Prints} from './Pictures';
import {Title, Chapter, End} from './Cards';
import {Clause, Telegram, Ledger} from './Paper';
import {Bars, Line, Chain, Scale} from './Data';
import {Route, City} from './Maps';

export const SHOTS: Record<string, React.FC<any>> = {
  film: Plate, photo: Plate, parallax: Plate, prints: Prints,
  title: Title, chapter: Chapter, end: End,
  clause: Clause, telegram: Telegram, ledger: Ledger,
  bars: Bars, line: Line, chain: Chain, scale: Scale,
  route: Route, city: City,
};
