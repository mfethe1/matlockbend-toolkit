'use client';

import { useState } from 'react';
import {
  Bell,
  Slack,
  MessageSquare,
  Webhook,
  CheckCircle2,
  XCircle,
  Loader2,
  Plus,
  Trash2,
  TestTube,
  ExternalLink,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { useToast } from '@/components/ui/use-toast';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Checkbox } from '@/components/ui/checkbox';

interface NotificationChannel {
  id: string;
  type: 'slack' | 'teams' | 'discord' | 'webhook';
  name: string;
  enabled: boolean;
  webhookUrl: string;
  events: string[];
  lastTest?: string;
  status: 'connected' | 'disconnected' | 'error';
}

const eventTypes = [
  { id: 'ticket.triaged', label: 'Ticket Triaged' },
  { id: 'ticket.assigned', label: 'Ticket Assigned' },
  { id: 'ticket.closed', label: 'Ticket Closed' },
  { id: 'pr.created', label: 'PR Created' },
  { id: 'pr.merged', label: 'PR Merged' },
  { id: 'agent.completed', label: 'Agent Completed' },
  { id: 'agent.failed', label: 'Agent Failed' },
  { id: 'billing.limit_warning', label: 'Usage Limit Warning' },
];

const channelIcons = {
  slack: Slack,
  teams: MessageSquare,
  discord: MessageSquare,
  webhook: Webhook,
};

const channelColors = {
  slack: 'bg-[#4A154B] hover:bg-[#3a1039]',
  teams: 'bg-[#6264A7] hover:bg-[#525499]',
  discord: 'bg-[#5865F2] hover:bg-[#4752C4]',
  webhook: 'bg-gray-700 hover:bg-gray-800',
};

// Mock data
const mockChannels: NotificationChannel[] = [
  {
    id: '1',
    type: 'slack',
    name: 'Engineering Slack',
    enabled: true,
    webhookUrl: 'https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXXXXXX',
    events: ['ticket.triaged', 'pr.created', 'agent.failed'],
    lastTest: '2024-01-31T10:00:00Z',
    status: 'connected',
  },
  {
    id: '2',
    type: 'discord',
    name: 'Dev Discord',
    enabled: true,
    webhookUrl: 'https://discord.com/api/webhooks/...',
    events: ['pr.merged', 'agent.completed'],
    lastTest: '2024-01-30T15:00:00Z',
    status: 'connected',
  },
];

export function NotificationSettings() {
  const { toast } = useToast();
  const [channels, setChannels] = useState<NotificationChannel[]>(mockChannels);
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false);
  const [isTestingChannel, setIsTestingChannel] = useState<string | null>(null);
  
  // New channel form state
  const [newChannel, setNewChannel] = useState({
    type: 'slack' as NotificationChannel['type'],
    name: '',
    webhookUrl: '',
    events: [] as string[],
  });

  const handleToggleChannel = (channelId: string) => {
    setChannels((prev) =>
      prev.map((c) =>
        c.id === channelId ? { ...c, enabled: !c.enabled } : c
      )
    );
    toast({
      title: 'Channel updated',
      description: 'Notification channel settings saved.',
    });
  };

  const handleTestChannel = async (channelId: string) => {
    setIsTestingChannel(channelId);
    try {
      // In production, call API
      await new Promise((resolve) => setTimeout(resolve, 2000));
      toast({
        title: 'Test successful',
        description: 'A test notification was sent successfully.',
      });
    } catch (error) {
      toast({
        title: 'Test failed',
        description: 'Failed to send test notification.',
        variant: 'destructive',
      });
    } finally {
      setIsTestingChannel(null);
    }
  };

  const handleDeleteChannel = (channelId: string) => {
    setChannels((prev) => prev.filter((c) => c.id !== channelId));
    toast({
      title: 'Channel deleted',
      description: 'Notification channel has been removed.',
    });
  };

  const handleAddChannel = () => {
    const channel: NotificationChannel = {
      id: Date.now().toString(),
      ...newChannel,
      enabled: true,
      status: 'disconnected',
    };
    setChannels((prev) => [...prev, channel]);
    setIsAddDialogOpen(false);
    setNewChannel({ type: 'slack', name: '', webhookUrl: '', events: [] });
    toast({
      title: 'Channel added',
      description: 'New notification channel has been configured.',
    });
  };

  const handleEventToggle = (channelId: string, eventId: string) => {
    setChannels((prev) =>
      prev.map((c) => {
        if (c.id !== channelId) return c;
        const events = c.events.includes(eventId)
          ? c.events.filter((e) => e !== eventId)
          : [...c.events, eventId];
        return { ...c, events };
      })
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold flex items-center gap-2">
            <Bell className="h-6 w-6 text-primary" />
            Notification Integrations
          </h2>
          <p className="text-muted-foreground">
            Configure how and where you receive notifications
          </p>
        </div>
        
        <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="h-4 w-4 mr-2" />
              Add Channel
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[500px]">
            <DialogHeader>
              <DialogTitle>Add Notification Channel</DialogTitle>
              <DialogDescription>
                Configure a new notification channel for alerts and updates.
              </DialogDescription>
            </DialogHeader>
            
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label>Channel Type</Label>
                <Select
                  value={newChannel.type}
                  onValueChange={(value: NotificationChannel['type']) =>
                    setNewChannel((prev) => ({ ...prev, type: value }))
                  }
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="slack">Slack</SelectItem>
                    <SelectItem value="teams">Microsoft Teams</SelectItem>
                    <SelectItem value="discord">Discord</SelectItem>
                    <SelectItem value="webhook">Generic Webhook</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="channel-name">Channel Name</Label>
                <Input
                  id="channel-name"
                  placeholder="e.g., Engineering Slack"
                  value={newChannel.name}
                  onChange={(e) =>
                    setNewChannel((prev) => ({ ...prev, name: e.target.value }))
                  }
                />
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="webhook-url">Webhook URL</Label>
                <Input
                  id="webhook-url"
                  type="url"
                  placeholder={`https://hooks.${newChannel.type}.com/...`}
                  value={newChannel.webhookUrl}
                  onChange={(e) =>
                    setNewChannel((prev) => ({ ...prev, webhookUrl: e.target.value }))
                  }
                />
                <p className="text-xs text-muted-foreground">
                  {newChannel.type === 'slack' && (
                    <>
                      Get your webhook URL from{' '}
                      <a
                        href="https://api.slack.com/messaging/webhooks"
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-primary hover:underline"
                      >
                        Slack API <ExternalLink className="inline h-3 w-3" />
                      </a>
                    </>
                  )}
                  {newChannel.type === 'discord' && (
                    <>
                      Get your webhook URL from Discord channel settings → Integrations
                    </>
                  )}
                </p>
              </div>
              
              <div className="space-y-2">
                <Label>Events to Notify</Label>
                <div className="grid grid-cols-2 gap-2">
                  {eventTypes.map((event) => (
                    <div key={event.id} className="flex items-center space-x-2">
                      <Checkbox
                        id={`new-${event.id}`}
                        checked={newChannel.events.includes(event.id)}
                        onCheckedChange={(checked) => {
                          if (checked) {
                            setNewChannel((prev) => ({
                              ...prev,
                              events: [...prev.events, event.id],
                            }));
                          } else {
                            setNewChannel((prev) => ({
                              ...prev,
                              events: prev.events.filter((e) => e !== event.id),
                            }));
                          }
                        }}
                      />
                      <label
                        htmlFor={`new-${event.id}`}
                        className="text-sm cursor-pointer"
                      >
                        {event.label}
                      </label>
                    </div>
                  ))}
                </div>
              </div>
            </div>
            
            <DialogFooter>
              <Button variant="outline" onClick={() => setIsAddDialogOpen(false)}>
                Cancel
              </Button>
              <Button
                onClick={handleAddChannel}
                disabled={!newChannel.name || !newChannel.webhookUrl}
              >
                Add Channel
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {/* Channels List */}
      <div className="space-y-4">
        {channels.map((channel) => {
          const Icon = channelIcons[channel.type];
          const isTesting = isTestingChannel === channel.id;
          
          return (
            <Card key={channel.id}>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-lg ${channelColors[channel.type]} text-white`}>
                      <Icon className="h-5 w-5" />
                    </div>
                    <div>
                      <CardTitle className="text-base flex items-center gap-2">
                        {channel.name}
                        {channel.status === 'connected' ? (
                          <Badge variant="outline" className="text-green-600 text-xs">
                            <CheckCircle2 className="h-3 w-3 mr-1" />
                            Connected
                          </Badge>
                        ) : channel.status === 'error' ? (
                          <Badge variant="outline" className="text-red-600 text-xs">
                            <XCircle className="h-3 w-3 mr-1" />
                            Error
                          </Badge>
                        ) : null}
                      </CardTitle>
                      <CardDescription className="capitalize">
                        {channel.type} integration
                      </CardDescription>
                    </div>
                  </div>
                  <Switch
                    checked={channel.enabled}
                    onCheckedChange={() => handleToggleChannel(channel.id)}
                  />
                </div>
              </CardHeader>
              
              <CardContent className="space-y-4">
                {/* Webhook URL */}
                <div className="space-y-1">
                  <Label className="text-xs text-muted-foreground">Webhook URL</Label>
                  <code className="block text-xs bg-muted px-2 py-1 rounded truncate">
                    {channel.webhookUrl.slice(0, 50)}...
                  </code>
                </div>
                
                {/* Events */}
                <div className="space-y-2">
                  <Label className="text-xs text-muted-foreground">Subscribed Events</Label>
                  <div className="flex flex-wrap gap-2">
                    {eventTypes.map((event) => {
                      const isSubscribed = channel.events.includes(event.id);
                      return (
                        <Badge
                          key={event.id}
                          variant={isSubscribed ? 'default' : 'outline'}
                          className={`cursor-pointer ${
                            isSubscribed ? '' : 'text-muted-foreground'
                          }`}
                          onClick={() => handleEventToggle(channel.id, event.id)}
                        >
                          {isSubscribed && <CheckCircle2 className="h-3 w-3 mr-1" />}
                          {event.label}
                        </Badge>
                      );
                    })}
                  </div>
                </div>
              </CardContent>
              
              <CardFooter className="border-t pt-4">
                <div className="flex justify-between w-full">
                  <div className="text-xs text-muted-foreground">
                    {channel.lastTest && (
                      <>Last tested: {new Date(channel.lastTest).toLocaleDateString()}</>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleTestChannel(channel.id)}
                      disabled={isTesting}
                    >
                      {isTesting ? (
                        <Loader2 className="h-4 w-4 mr-1 animate-spin" />
                      ) : (
                        <TestTube className="h-4 w-4 mr-1" />
                      )}
                      Test
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-red-600 hover:text-red-700"
                      onClick={() => handleDeleteChannel(channel.id)}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardFooter>
            </Card>
          );
        })}
        
        {channels.length === 0 && (
          <Card>
            <CardContent className="py-12 text-center">
              <Bell className="h-12 w-12 mx-auto text-muted-foreground/50 mb-4" />
              <h3 className="font-medium mb-1">No notification channels configured</h3>
              <p className="text-sm text-muted-foreground mb-4">
                Add a channel to start receiving notifications
              </p>
              <Button onClick={() => setIsAddDialogOpen(true)}>
                <Plus className="h-4 w-4 mr-2" />
                Add Channel
              </Button>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}

export default NotificationSettings;
