'use client';

import useSWR from 'swr';
import { getSDKFlags, evaluateFlag, Environment, SDKFlag } from '@/lib/api';
import { useState, useEffect, useCallback, useMemo } from 'react';

const POLLING_INTERVAL = 10000; // 10 seconds

interface UseFlagsOptions {
  env?: Environment;
  userId?: string;
  polling?: boolean;
  pollingInterval?: number;
}

interface UseFlagsReturn {
  flags: Record<string, SDKFlag>;
  isLoading: boolean;
  error: Error | null;
  isEnabled: (key: string) => boolean;
  evaluateForUser: (key: string, userId: string) => Promise<boolean>;
  refresh: () => void;
}

export function useFlags(options: UseFlagsOptions = {}): UseFlagsReturn {
  const {
    env = 'prod',
    userId,
    polling = true,
    pollingInterval = POLLING_INTERVAL,
  } = options;

  const { data, error, isLoading, mutate } = useSWR(
    ['sdk-flags', env],
    () => getSDKFlags(env),
    {
      refreshInterval: polling ? pollingInterval : 0,
      revalidateOnFocus: true,
      dedupingInterval: 2000,
    }
  );

  // Convert array to record for easy access
  const flags = useMemo(() => {
    if (!data) return {};
    return data.reduce((acc, flag) => {
      acc[flag.key] = flag;
      return acc;
    }, {} as Record<string, SDKFlag>);
  }, [data]);

  // Check if flag is enabled (with local evaluation)
  const isEnabled = useCallback(
    (key: string): boolean => {
      const flag = flags[key];
      if (!flag) return false;
      if (!flag.enabled) return false;

      // Check allowlist
      if (userId && flag.allowlist.includes(userId)) {
        return true;
      }

      // Check rollout (simplified local evaluation)
      if (flag.rollout_percent >= 100) return true;
      if (flag.rollout_percent <= 0) return false;

      // Consistent hashing for rollout
      if (userId) {
        const hash = simpleHash(`${key}:${userId}`);
        const bucket = hash % 100;
        return bucket < flag.rollout_percent;
      }

      return false;
    },
    [flags, userId]
  );

  // Evaluate flag on server (for accurate results)
  const evaluateForUser = useCallback(
    async (key: string, evalUserId: string): Promise<boolean> => {
      try {
        const result = await evaluateFlag(key, evalUserId, env);
        return result.enabled;
      } catch {
        return false;
      }
    },
    [env]
  );

  const refresh = useCallback(() => {
    mutate();
  }, [mutate]);

  return {
    flags,
    isLoading,
    error: error || null,
    isEnabled,
    evaluateForUser,
    refresh,
  };
}

// Simple hash function for consistent rollout
function simpleHash(str: string): number {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    const char = str.charCodeAt(i);
    hash = (hash << 5) - hash + char;
    hash = hash & hash;
  }
  return Math.abs(hash);
}

// Hook for single flag
export function useFlag(key: string, options: UseFlagsOptions = {}) {
  const { flags, isLoading, error, isEnabled } = useFlags(options);

  return {
    flag: flags[key] || null,
    isEnabled: isEnabled(key),
    isLoading,
    error,
  };
}
