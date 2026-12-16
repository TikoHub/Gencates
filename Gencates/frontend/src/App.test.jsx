import { render, screen } from '@testing-library/react';
import App from './App';

test('shows the loading screen on start', () => {
  render(<App />);
  expect(screen.getByText('loading...')).toBeInTheDocument();
});
