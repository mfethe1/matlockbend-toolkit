import { render, screen, fireEvent } from '@testing-library/react';
import {
  EmptyState,
  EmptyInbox,
  EmptySearchResults,
  EmptyTickets,
  EmptyTeamMembers,
  ErrorState,
} from '@/components/ui/empty-state';

describe('EmptyState', () => {
  it('renders title and description', () => {
    render(
      <EmptyState
        title="No items"
        description="Create your first item to get started."
      />
    );

    expect(screen.getByText('No items')).toBeInTheDocument();
    expect(screen.getByText('Create your first item to get started.')).toBeInTheDocument();
  });

  it('renders action button when provided', () => {
    const handleClick = jest.fn();
    render(
      <EmptyState
        title="No items"
        action={{ label: 'Create item', onClick: handleClick }}
      />
    );

    const button = screen.getByRole('button', { name: 'Create item' });
    fireEvent.click(button);

    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('renders secondary action when provided', () => {
    const primaryClick = jest.fn();
    const secondaryClick = jest.fn();
    render(
      <EmptyState
        title="No items"
        action={{ label: 'Primary', onClick: primaryClick }}
        secondaryAction={{ label: 'Secondary', onClick: secondaryClick }}
      />
    );

    expect(screen.getByRole('button', { name: 'Primary' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Secondary' })).toBeInTheDocument();
  });

  it('applies size classes correctly', () => {
    const { rerender } = render(
      <EmptyState title="Test" size="sm" />
    );
    // Small size should have smaller padding
    expect(screen.getByText('Test').className).toContain('text-sm');

    rerender(<EmptyState title="Test" size="lg" />);
    expect(screen.getByText('Test').className).toContain('text-lg');
  });
});

describe('Pre-configured empty states', () => {
  it('renders EmptyInbox', () => {
    render(<EmptyInbox />);
    expect(screen.getByText('Your inbox is empty')).toBeInTheDocument();
  });

  it('renders EmptySearchResults with query', () => {
    render(<EmptySearchResults query="test search" />);
    expect(screen.getByText(/We couldn't find anything matching "test search"/)).toBeInTheDocument();
  });

  it('renders EmptySearchResults with clear action', () => {
    const handleClear = jest.fn();
    render(<EmptySearchResults onClear={handleClear} />);

    const clearButton = screen.getByRole('button', { name: 'Clear search' });
    fireEvent.click(clearButton);

    expect(handleClear).toHaveBeenCalledTimes(1);
  });

  it('renders EmptyTickets with create action', () => {
    const handleCreate = jest.fn();
    render(<EmptyTickets onCreateTicket={handleCreate} />);

    expect(screen.getByText('No tickets yet')).toBeInTheDocument();

    const createButton = screen.getByRole('button', { name: 'Create ticket' });
    fireEvent.click(createButton);

    expect(handleCreate).toHaveBeenCalledTimes(1);
  });

  it('renders EmptyTeamMembers with invite action', () => {
    const handleInvite = jest.fn();
    render(<EmptyTeamMembers onInvite={handleInvite} />);

    expect(screen.getByText('No team members')).toBeInTheDocument();

    const inviteButton = screen.getByRole('button', { name: 'Invite team member' });
    fireEvent.click(inviteButton);

    expect(handleInvite).toHaveBeenCalledTimes(1);
  });

  it('renders ErrorState with retry action', () => {
    const handleRetry = jest.fn();
    render(<ErrorState message="Something went wrong" onRetry={handleRetry} />);

    expect(screen.getByText('Error')).toBeInTheDocument();
    expect(screen.getByText('Something went wrong')).toBeInTheDocument();

    const retryButton = screen.getByRole('button', { name: 'Try again' });
    fireEvent.click(retryButton);

    expect(handleRetry).toHaveBeenCalledTimes(1);
  });
});
