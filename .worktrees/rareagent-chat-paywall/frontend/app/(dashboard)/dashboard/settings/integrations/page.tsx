'use client';

import { useState, useEffect } from 'react';
import { useSession } from 'next-auth/react';
import Link from 'next/link';
import {
  ArrowLeft,
  ExternalLink,
  CheckCircle2,
  XCircle,
  Loader2,
  RefreshCw,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useToast } from '@/components/ui/use-toast';

interface Integration {
  id: string;
  type: 'jira' | 'github' | 'gitlab';
  name: string;
  status: 'connected' | 'disconnected' | 'error';
  connected_at?: string;
  metadata?: Record<string, unknown>;
}

const integrationConfigs = [
  {
    type: 'jira' as const,
    name: 'Jira',
    description: 'Connect your Jira workspace to automatically import and sync tickets.',
    icon: '/icons/jira.svg',
    color: 'bg-blue-500',
  },
  {
    type: 'github' as const,
    name: 'GitHub',
    description: 'Connect GitHub to import issues and create pull requests from AI recommendations.',
    icon: '/icons/github.svg',
    color: 'bg-gray-900',
  },
];

export default function IntegrationsPage() {
  const { data: session } = useSession();
  const { toast } = useToast();
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState<string | null>(null);

  useEffect(() => {
    fetchIntegrations();
  }, [session]);

  // Listen for OAuth callback messages from popup
  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      if (event.data?.type === 'github-connected') {
        fetchIntegrations();
        toast({
          title: 'GitHub Connected',
          description: 'GitHub integration connected successfully.',
        });
      } else if (event.data?.type === 'jira-connected') {
        fetchIntegrations();
        toast({
          title: 'Jira Connected',
          description: 'Jira integration connected successfully.',
        });
      }
    };

    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, []);

  const fetchIntegrations = async () => {
    try {
      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      };
      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const orgId = session?.organization?.id;
      const url = orgId ? `/api/v1/integrations?org_id=${orgId}` : '/api/v1/integrations';
      const response = await fetch(url, { headers });
      
      if (response.ok) {
        const data = await response.json();
        setIntegrations(data.integrations || []);
      }
    } catch (error) {
      console.error('Failed to fetch integrations:', error);
    } finally {
      setLoading(false);
    }
  };

  const connectIntegration = async (type: 'jira' | 'github') => {
    setConnecting(type);

    try {
      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      };
      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const orgId = session?.organization?.id;
      if (!orgId) {
        throw new Error('No organization found. Please log in again.');
      }

      const redirectUri = encodeURIComponent(`${window.location.origin}/api/v1/integrations/${type}/callback`);
      const baseEndpoint = type === 'jira' 
        ? '/api/v1/integrations/jira/auth-url'
        : '/api/v1/integrations/github/install-url';
      
      const endpoint = `${baseEndpoint}?org_id=${orgId}&redirect_uri=${redirectUri}`;

      const response = await fetch(endpoint, { headers });
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || errorData.message || 'Failed to get authorization URL');
      }

      const data = await response.json();
      
      // Open OAuth flow in new window
      window.open(data.url, '_blank', 'width=600,height=700');

      toast({
        title: 'Authorization started',
        description: `Complete the ${type === 'jira' ? 'Jira' : 'GitHub'} authorization in the new window.`,
      });
    } catch (error) {
      toast({
        title: 'Connection failed',
        description: error instanceof Error ? error.message : 'Failed to start connection',
        variant: 'destructive',
      });
    } finally {
      setConnecting(null);
    }
  };

  const disconnectIntegration = async (integrationId: string) => {
    try {
      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      };
      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const orgId = session?.organization?.id;
      const url = orgId 
        ? `/api/v1/integrations/${integrationId}?org_id=${orgId}` 
        : `/api/v1/integrations/${integrationId}`;
      
      const response = await fetch(url, {
        method: 'DELETE',
        headers,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Failed to disconnect');
      }

      toast({
        title: 'Disconnected',
        description: 'Integration has been disconnected.',
      });

      fetchIntegrations();
    } catch (error) {
      toast({
        title: 'Error',
        description: error instanceof Error ? error.message : 'Failed to disconnect',
        variant: 'destructive',
      });
    }
  };

  const getIntegrationStatus = (type: string) => {
    return integrations.find((i) => i.type === type);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" asChild>
          <Link href="/dashboard/settings">
            <ArrowLeft className="h-4 w-4" />
          </Link>
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Integrations</h1>
          <p className="text-muted-foreground">
            Connect your tools to enable AI-powered ticket management.
          </p>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {integrationConfigs.map((config) => {
          const integration = getIntegrationStatus(config.type);
          const isConnected = integration?.status === 'connected';
          const isConnecting = connecting === config.type;

          return (
            <Card key={config.type}>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className={`h-10 w-10 rounded-lg ${config.color} flex items-center justify-center text-white font-bold`}>
                      {config.name[0]}
                    </div>
                    <div>
                      <CardTitle className="text-lg">{config.name}</CardTitle>
                      {isConnected ? (
                        <Badge variant="outline" className="text-green-600 border-green-600">
                          <CheckCircle2 className="h-3 w-3 mr-1" />
                          Connected
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="text-muted-foreground">
                          <XCircle className="h-3 w-3 mr-1" />
                          Not connected
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
                <CardDescription className="mt-2">
                  {config.description}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {isConnected ? (
                  <div className="space-y-4">
                    {integration?.connected_at && (
                      <p className="text-sm text-muted-foreground">
                        Connected on {new Date(integration.connected_at).toLocaleDateString()}
                      </p>
                    )}
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => fetchIntegrations()}
                      >
                        <RefreshCw className="h-4 w-4 mr-1" />
                        Sync
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        className="text-destructive"
                        onClick={() => disconnectIntegration(integration.id)}
                      >
                        Disconnect
                      </Button>
                    </div>
                  </div>
                ) : (
                  <Button
                    onClick={() => connectIntegration(config.type)}
                    disabled={isConnecting}
                    className="w-full"
                  >
                    {isConnecting ? (
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <ExternalLink className="h-4 w-4 mr-2" />
                    )}
                    Connect {config.name}
                  </Button>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>How it works</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 md:grid-cols-3">
            <div className="space-y-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-bold">
                1
              </div>
              <h3 className="font-medium">Connect your tools</h3>
              <p className="text-sm text-muted-foreground">
                Link Jira for ticket management and GitHub for code repositories.
              </p>
            </div>
            <div className="space-y-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-bold">
                2
              </div>
              <h3 className="font-medium">AI analyzes tickets</h3>
              <p className="text-sm text-muted-foreground">
                Our AI triages tickets, identifies code changes, and generates recommendations.
              </p>
            </div>
            <div className="space-y-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-primary-foreground text-sm font-bold">
                3
              </div>
              <h3 className="font-medium">Review and commit</h3>
              <p className="text-sm text-muted-foreground">
                Review AI suggestions and approve to create pull requests automatically.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
