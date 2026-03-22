import { createLogger, type LogTransport, type LogEntry } from '@/lib/observability/logger';

describe('Logger', () => {
  let consoleDebugSpy: jest.SpyInstance;
  let consoleInfoSpy: jest.SpyInstance;
  let consoleWarnSpy: jest.SpyInstance;
  let consoleErrorSpy: jest.SpyInstance;

  beforeEach(() => {
    consoleDebugSpy = jest.spyOn(console, 'debug').mockImplementation();
    consoleInfoSpy = jest.spyOn(console, 'info').mockImplementation();
    consoleWarnSpy = jest.spyOn(console, 'warn').mockImplementation();
    consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  describe('log levels', () => {
    it('logs debug messages', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      logger.debug('Debug message');

      expect(consoleDebugSpy).toHaveBeenCalled();
    });

    it('logs info messages', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      logger.info('Info message');

      expect(consoleInfoSpy).toHaveBeenCalled();
    });

    it('logs warn messages', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      logger.warn('Warn message');

      expect(consoleWarnSpy).toHaveBeenCalled();
    });

    it('logs error messages', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      logger.error('Error message');

      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    it('respects minLevel setting', () => {
      const logger = createLogger({ minLevel: 'warn', timestamps: false });

      logger.debug('Debug');
      logger.info('Info');
      logger.warn('Warn');
      logger.error('Error');

      expect(consoleDebugSpy).not.toHaveBeenCalled();
      expect(consoleInfoSpy).not.toHaveBeenCalled();
      expect(consoleWarnSpy).toHaveBeenCalled();
      expect(consoleErrorSpy).toHaveBeenCalled();
    });
  });

  describe('context', () => {
    it('includes context in log output', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      logger.info('Message', { userId: '123' });

      expect(consoleInfoSpy).toHaveBeenCalledWith(
        expect.any(String),
        expect.any(String),
        expect.objectContaining({ userId: '123' })
      );
    });

    it('includes global context in all logs', () => {
      const logger = createLogger({
        minLevel: 'debug',
        timestamps: false,
        globalContext: { app: 'test' },
      });
      logger.info('Message', { userId: '123' });

      expect(consoleInfoSpy).toHaveBeenCalledWith(
        expect.any(String),
        expect.any(String),
        expect.objectContaining({ app: 'test', userId: '123' })
      );
    });
  });

  describe('error handling', () => {
    it('formats Error objects', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      const error = new Error('Test error');
      logger.error('An error occurred', error);

      expect(consoleErrorSpy).toHaveBeenCalledWith(
        expect.any(String),
        expect.any(String),
        expect.objectContaining({
          name: 'Error',
          message: 'Test error',
        })
      );
    });

    it('handles non-Error objects', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      logger.error('An error occurred', 'string error');

      expect(consoleErrorSpy).toHaveBeenCalled();
    });
  });

  describe('transports', () => {
    it('sends logs to transports', async () => {
      const transport: LogTransport = {
        name: 'test',
        send: jest.fn(),
      };

      const logger = createLogger({
        minLevel: 'debug',
        timestamps: false,
        console: false,
        transports: [transport],
      });

      logger.error('Error message');
      await logger.flush();

      expect(transport.send).toHaveBeenCalledWith(
        expect.objectContaining({
          level: 'error',
          message: 'Error message',
        })
      );
    });

    it('handles transport errors gracefully', async () => {
      const failingTransport: LogTransport = {
        name: 'failing',
        send: jest.fn().mockRejectedValue(new Error('Transport failed')),
      };

      const logger = createLogger({
        minLevel: 'debug',
        console: false,
        transports: [failingTransport],
      });

      // Should not throw
      logger.error('Message');
      await expect(logger.flush()).resolves.not.toThrow();
    });
  });

  describe('child logger', () => {
    it('inherits parent context', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      const childLogger = logger.child({ service: 'auth' });

      childLogger.info('Child message', { userId: '123' });

      expect(consoleInfoSpy).toHaveBeenCalledWith(
        expect.any(String),
        expect.any(String),
        expect.objectContaining({ service: 'auth', userId: '123' })
      );
    });

    it('can be nested', () => {
      const logger = createLogger({ minLevel: 'debug', timestamps: false });
      const child1 = logger.child({ level1: 'a' });
      const child2 = child1.child({ level2: 'b' });

      child2.info('Nested message');

      expect(consoleInfoSpy).toHaveBeenCalledWith(
        expect.any(String),
        expect.any(String),
        expect.objectContaining({ level1: 'a', level2: 'b' })
      );
    });
  });

  describe('configuration', () => {
    it('can be reconfigured', () => {
      const logger = createLogger({ minLevel: 'error', timestamps: false });

      logger.info('Should not log');
      expect(consoleInfoSpy).not.toHaveBeenCalled();

      logger.configure({ minLevel: 'info' });

      logger.info('Should log now');
      expect(consoleInfoSpy).toHaveBeenCalled();
    });

    it('can disable console output', () => {
      const logger = createLogger({ console: false });

      logger.info('Message');
      logger.error('Error');

      expect(consoleInfoSpy).not.toHaveBeenCalled();
      expect(consoleErrorSpy).not.toHaveBeenCalled();
    });
  });
});
