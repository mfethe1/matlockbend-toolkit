import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';

// Mock form component for testing edge cases
function SubmitForm({
  onSubmit,
  validateAsync,
}: {
  onSubmit: (data: { value: string }) => Promise<void>;
  validateAsync?: (value: string) => Promise<boolean>;
}) {
  const [value, setValue] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (validateAsync) {
      setIsValidating(true);
      try {
        const isValid = await validateAsync(value);
        if (!isValid) {
          setError('Validation failed');
          setIsValidating(false);
          return;
        }
      } catch (err) {
        setError('Validation error');
        setIsValidating(false);
        return;
      }
      setIsValidating(false);
    }

    setIsSubmitting(true);
    try {
      await onSubmit({ value });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Submit failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} data-testid="form">
      <input
        type="text"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={isSubmitting}
        aria-label="Value"
        data-testid="input"
      />
      <button
        type="submit"
        disabled={isSubmitting || isValidating}
        data-testid="submit-button"
      >
        {isSubmitting ? 'Submitting...' : isValidating ? 'Validating...' : 'Submit'}
      </button>
      {error && <div role="alert" data-testid="error">{error}</div>}
    </form>
  );
}

describe('Form Submission Edge Cases', () => {
  describe('Double Submit Prevention', () => {
    it('prevents rapid double clicks on submit', async () => {
      const user = userEvent.setup();
      const onSubmit = jest.fn().mockImplementation(
        () => new Promise(resolve => setTimeout(resolve, 100))
      );

      render(<SubmitForm onSubmit={onSubmit} />);

      await user.type(screen.getByTestId('input'), 'test');

      // Rapid clicks
      const button = screen.getByTestId('submit-button');
      await user.click(button);
      await user.click(button);
      await user.click(button);

      await waitFor(() => {
        expect(onSubmit).toHaveBeenCalledTimes(1);
      });
    });

    it('disables input during submission', async () => {
      const user = userEvent.setup();
      let resolveSubmit: () => void;
      const onSubmit = jest.fn().mockImplementation(
        () => new Promise(resolve => { resolveSubmit = resolve; })
      );

      render(<SubmitForm onSubmit={onSubmit} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(screen.getByTestId('input')).toBeDisabled();
      });

      resolveSubmit!();

      await waitFor(() => {
        expect(screen.getByTestId('input')).not.toBeDisabled();
      });
    });
  });

  describe('Async Validation', () => {
    it('validates before submit', async () => {
      const user = userEvent.setup();
      const onSubmit = jest.fn().mockResolvedValue(undefined);
      const validateAsync = jest.fn().mockResolvedValue(true);

      render(<SubmitForm onSubmit={onSubmit} validateAsync={validateAsync} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(validateAsync).toHaveBeenCalledWith('test');
        expect(onSubmit).toHaveBeenCalled();
      });
    });

    it('prevents submit on validation failure', async () => {
      const user = userEvent.setup();
      const onSubmit = jest.fn();
      const validateAsync = jest.fn().mockResolvedValue(false);

      render(<SubmitForm onSubmit={onSubmit} validateAsync={validateAsync} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(screen.getByTestId('error')).toHaveTextContent('Validation failed');
        expect(onSubmit).not.toHaveBeenCalled();
      });
    });

    it('handles validation error', async () => {
      const user = userEvent.setup();
      const onSubmit = jest.fn();
      const validateAsync = jest.fn().mockRejectedValue(new Error('Network error'));

      render(<SubmitForm onSubmit={onSubmit} validateAsync={validateAsync} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(screen.getByTestId('error')).toHaveTextContent('Validation error');
        expect(onSubmit).not.toHaveBeenCalled();
      });
    });

    it('shows validating state', async () => {
      const user = userEvent.setup();
      let resolveValidation: (value: boolean) => void;
      const validateAsync = jest.fn().mockImplementation(
        () => new Promise(resolve => { resolveValidation = resolve; })
      );

      render(<SubmitForm onSubmit={jest.fn()} validateAsync={validateAsync} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      expect(screen.getByTestId('submit-button')).toHaveTextContent('Validating...');

      resolveValidation!(true);
    });
  });

  describe('Submit Error Handling', () => {
    it('displays error on submit failure', async () => {
      const user = userEvent.setup();
      const onSubmit = jest.fn().mockRejectedValue(new Error('Server error'));

      render(<SubmitForm onSubmit={onSubmit} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(screen.getByTestId('error')).toHaveTextContent('Server error');
      });
    });

    it('clears error on new submit attempt', async () => {
      const user = userEvent.setup();
      const onSubmit = jest.fn()
        .mockRejectedValueOnce(new Error('First error'))
        .mockResolvedValueOnce(undefined);

      render(<SubmitForm onSubmit={onSubmit} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(screen.getByTestId('error')).toBeInTheDocument();
      });

      // Second submit
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(screen.queryByTestId('error')).not.toBeInTheDocument();
      });
    });

    it('handles non-Error thrown values', async () => {
      const user = userEvent.setup();
      const onSubmit = jest.fn().mockRejectedValue('String error');

      render(<SubmitForm onSubmit={onSubmit} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      await waitFor(() => {
        expect(screen.getByTestId('error')).toHaveTextContent('Submit failed');
      });
    });
  });

  describe('Button States', () => {
    it('shows submitting text', async () => {
      const user = userEvent.setup();
      let resolveSubmit: () => void;
      const onSubmit = jest.fn().mockImplementation(
        () => new Promise(resolve => { resolveSubmit = resolve; })
      );

      render(<SubmitForm onSubmit={onSubmit} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      expect(screen.getByTestId('submit-button')).toHaveTextContent('Submitting...');

      resolveSubmit!();

      await waitFor(() => {
        expect(screen.getByTestId('submit-button')).toHaveTextContent('Submit');
      });
    });

    it('button is disabled during submit', async () => {
      const user = userEvent.setup();
      let resolveSubmit: () => void;
      const onSubmit = jest.fn().mockImplementation(
        () => new Promise(resolve => { resolveSubmit = resolve; })
      );

      render(<SubmitForm onSubmit={onSubmit} />);

      await user.type(screen.getByTestId('input'), 'test');
      await user.click(screen.getByTestId('submit-button'));

      expect(screen.getByTestId('submit-button')).toBeDisabled();

      resolveSubmit!();

      await waitFor(() => {
        expect(screen.getByTestId('submit-button')).not.toBeDisabled();
      });
    });
  });
});

describe('Form Input Edge Cases', () => {
  function TextInput({ maxLength }: { maxLength?: number }) {
    const [value, setValue] = useState('');

    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      const newValue = e.target.value;
      if (maxLength && newValue.length > maxLength) {
        return;
      }
      setValue(newValue);
    };

    return (
      <div>
        <input
          type="text"
          value={value}
          onChange={handleChange}
          data-testid="text-input"
          aria-label="Text input"
        />
        <span data-testid="char-count">{value.length}</span>
      </div>
    );
  }

  it('enforces max length', async () => {
    const user = userEvent.setup();
    render(<TextInput maxLength={5} />);

    await user.type(screen.getByTestId('text-input'), 'abcdefgh');

    expect(screen.getByTestId('text-input')).toHaveValue('abcde');
    expect(screen.getByTestId('char-count')).toHaveTextContent('5');
  });

  it('handles pasting text that exceeds max length', async () => {
    const user = userEvent.setup();
    render(<TextInput maxLength={5} />);

    const input = screen.getByTestId('text-input');
    await user.click(input);

    // Simulate paste by typing quickly
    await user.type(input, 'longer text here');

    expect(screen.getByTestId('char-count')).toHaveTextContent('5');
  });

  it('allows exactly max length characters', async () => {
    const user = userEvent.setup();
    render(<TextInput maxLength={5} />);

    await user.type(screen.getByTestId('text-input'), 'exact');

    expect(screen.getByTestId('text-input')).toHaveValue('exact');
    expect(screen.getByTestId('char-count')).toHaveTextContent('5');
  });

  it('handles empty input', async () => {
    render(<TextInput maxLength={5} />);

    expect(screen.getByTestId('text-input')).toHaveValue('');
    expect(screen.getByTestId('char-count')).toHaveTextContent('0');
  });
});

describe('Form Reset Edge Cases', () => {
  function ResettableForm() {
    const [value, setValue] = useState('');
    const [submitted, setSubmitted] = useState(false);

    const handleSubmit = (e: React.FormEvent) => {
      e.preventDefault();
      setSubmitted(true);
    };

    const handleReset = () => {
      setValue('');
      setSubmitted(false);
    };

    return (
      <form onSubmit={handleSubmit} onReset={handleReset} data-testid="form">
        <input
          type="text"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          data-testid="input"
          aria-label="Value"
        />
        <button type="submit" data-testid="submit">Submit</button>
        <button type="reset" data-testid="reset">Reset</button>
        {submitted && <div data-testid="submitted">Submitted: {value}</div>}
      </form>
    );
  }

  it('resets form to initial state', async () => {
    const user = userEvent.setup();
    render(<ResettableForm />);

    await user.type(screen.getByTestId('input'), 'test value');
    await user.click(screen.getByTestId('submit'));

    expect(screen.getByTestId('submitted')).toBeInTheDocument();

    await user.click(screen.getByTestId('reset'));

    expect(screen.getByTestId('input')).toHaveValue('');
    expect(screen.queryByTestId('submitted')).not.toBeInTheDocument();
  });

  it('can submit after reset', async () => {
    const user = userEvent.setup();
    render(<ResettableForm />);

    await user.type(screen.getByTestId('input'), 'first');
    await user.click(screen.getByTestId('submit'));
    await user.click(screen.getByTestId('reset'));

    await user.type(screen.getByTestId('input'), 'second');
    await user.click(screen.getByTestId('submit'));

    expect(screen.getByTestId('submitted')).toHaveTextContent('Submitted: second');
  });
});

describe('Keyboard Navigation', () => {
  function MultiFieldForm() {
    return (
      <form>
        <input data-testid="field-1" aria-label="Field 1" />
        <input data-testid="field-2" aria-label="Field 2" />
        <input data-testid="field-3" aria-label="Field 3" />
        <button type="submit" data-testid="submit">Submit</button>
      </form>
    );
  }

  it('tabs through fields in order', async () => {
    const user = userEvent.setup();
    render(<MultiFieldForm />);

    await user.click(screen.getByTestId('field-1'));
    expect(screen.getByTestId('field-1')).toHaveFocus();

    await user.tab();
    expect(screen.getByTestId('field-2')).toHaveFocus();

    await user.tab();
    expect(screen.getByTestId('field-3')).toHaveFocus();

    await user.tab();
    expect(screen.getByTestId('submit')).toHaveFocus();
  });

  it('shift-tabs in reverse order', async () => {
    const user = userEvent.setup();
    render(<MultiFieldForm />);

    await user.click(screen.getByTestId('submit'));
    expect(screen.getByTestId('submit')).toHaveFocus();

    await user.tab({ shift: true });
    expect(screen.getByTestId('field-3')).toHaveFocus();

    await user.tab({ shift: true });
    expect(screen.getByTestId('field-2')).toHaveFocus();
  });
});

describe('Concurrent Operations', () => {
  function ConcurrentForm({
    onSubmit,
  }: {
    onSubmit: (value: string) => Promise<void>;
  }) {
    const [value, setValue] = useState('');
    const [results, setResults] = useState<string[]>([]);
    const [isSubmitting, setIsSubmitting] = useState(false);

    const handleSubmit = async () => {
      if (isSubmitting) return;
      setIsSubmitting(true);
      try {
        await onSubmit(value);
        setResults(prev => [...prev, value]);
      } finally {
        setIsSubmitting(false);
      }
    };

    return (
      <div>
        <input
          value={value}
          onChange={(e) => setValue(e.target.value)}
          data-testid="input"
          aria-label="Value"
        />
        <button onClick={handleSubmit} disabled={isSubmitting} data-testid="submit">
          Submit
        </button>
        <ul data-testid="results">
          {results.map((r, i) => <li key={i}>{r}</li>)}
        </ul>
      </div>
    );
  }

  it('processes submissions in order', async () => {
    const user = userEvent.setup();
    const delays = [100, 50, 150]; // Different delays
    let callIndex = 0;

    const onSubmit = jest.fn().mockImplementation((value: string) => {
      const delay = delays[callIndex++ % delays.length];
      return new Promise(resolve => setTimeout(resolve, delay));
    });

    render(<ConcurrentForm onSubmit={onSubmit} />);

    // Submit multiple values sequentially
    const input = screen.getByTestId('input');
    const submit = screen.getByTestId('submit');

    await user.clear(input);
    await user.type(input, 'first');
    await user.click(submit);

    await waitFor(() => expect(submit).not.toBeDisabled());

    await user.clear(input);
    await user.type(input, 'second');
    await user.click(submit);

    await waitFor(() => expect(submit).not.toBeDisabled());

    const results = screen.getByTestId('results');
    expect(results).toHaveTextContent('first');
    expect(results).toHaveTextContent('second');
  });
});
