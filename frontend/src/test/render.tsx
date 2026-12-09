import { render } from '@testing-library/react';
import type { ReactElement } from 'react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

/** Renders an element at a route path, e.g. renderRoute('/tickets/:ticketId', <Page />, '/tickets/5'). */
export function renderRoute(path: string, element: ReactElement, initialEntry: string = path) {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <Routes>
        <Route path={path} element={element} />
        <Route path="*" element={<LocationProbe />} />
      </Routes>
    </MemoryRouter>,
  );
}

function LocationProbe() {
  return <div data-testid="navigated-away" />;
}
