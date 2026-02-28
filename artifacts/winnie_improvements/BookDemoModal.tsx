import React from 'react';
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

export function BookDemoModal() {
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button size="lg" className="bg-primary text-primary-foreground hover:bg-primary/90">
          Book a Demo
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[800px] h-[600px]">
        <DialogHeader>
          <DialogTitle>Schedule a Demo with Our Team</DialogTitle>
          <DialogDescription>
            Choose a time that works for you. We'll show you how JiraFlow can automate your ticket management.
          </DialogDescription>
        </DialogHeader>
        <div className="flex-1 w-full h-full min-h-[500px]">
          <iframe
            src="https://cal.com/protelynx/30min"
            width="100%"
            height="100%"
            frameBorder="0"
            title="Book a Demo"
            style={{ minHeight: '500px' }}
          ></iframe>
        </div>
      </DialogContent>
    </Dialog>
  );
}
