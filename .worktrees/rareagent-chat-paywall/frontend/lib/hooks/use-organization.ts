'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { organizationsApi, type Organization, type OrganizationMember } from '@/lib/api';
import { useAuthStore } from '@/lib/store';

export function useOrganization() {
  const { setOrganization } = useAuthStore();

  return useQuery({
    queryKey: ['organization'],
    queryFn: async () => {
      const org = await organizationsApi.getCurrent();
      setOrganization(org);
      return org;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useUpdateOrganization() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: Partial<Organization>) => organizationsApi.update(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organization'] });
    },
  });
}

export function useOrganizationMembers() {
  return useQuery({
    queryKey: ['organizationMembers'],
    queryFn: organizationsApi.getMembers,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useInviteMember() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ email, role }: { email: string; role: string }) =>
      organizationsApi.inviteMember(email, role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizationMembers'] });
    },
  });
}

export function useRemoveMember() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (memberId: string) => organizationsApi.removeMember(memberId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizationMembers'] });
    },
  });
}

export function useUpdateMemberRole() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ memberId, role }: { memberId: string; role: string }) =>
      organizationsApi.updateMemberRole(memberId, role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizationMembers'] });
    },
  });
}
