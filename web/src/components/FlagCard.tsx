'use client';

import { Flag, FlagRule, Environment, updateFlagRule, deleteFlag } from '@/lib/api';
import { useState, useRef } from 'react';

interface FlagCardProps {
  flag: Flag;
  selectedEnv: Environment;
  onUpdate: () => void;
  onViewAudit: (flag: Flag) => void;
}

export default function FlagCard({ flag, selectedEnv, onUpdate, onViewAudit }: FlagCardProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [isUpdating, setIsUpdating] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [localRollout, setLocalRollout] = useState<number | null>(null);
  const isDraggingRef = useRef(false);

  const currentRule = flag.rules?.find((r) => r.env === selectedEnv);
  const displayRollout = localRollout ?? currentRule?.rollout_percent ?? 0;

  const handleToggle = async () => {
    if (!currentRule || isUpdating) return;
    setIsUpdating(true);
    try {
      await updateFlagRule(flag.key, selectedEnv, { enabled: !currentRule.enabled });
      onUpdate();
    } catch (error) {
      console.error('Failed to toggle flag:', error);
    } finally {
      setIsUpdating(false);
    }
  };

  const handleRolloutChange = (percent: number) => {
    isDraggingRef.current = true;
    setLocalRollout(percent);
  };

  const handleRolloutCommit = async () => {
    if (!currentRule || isUpdating || localRollout === null) return;
    isDraggingRef.current = false;

    if (localRollout === currentRule.rollout_percent) {
      setLocalRollout(null);
      return;
    }

    setIsUpdating(true);
    try {
      await updateFlagRule(flag.key, selectedEnv, { rollout_percent: localRollout });
      onUpdate();
    } catch (error) {
      console.error('Failed to update rollout:', error);
    } finally {
      setIsUpdating(false);
      setLocalRollout(null);
    }
  };

  const handleDelete = async () => {
    setIsDeleting(true);
    try {
      await deleteFlag(flag.key);
      onUpdate();
    } catch (error) {
      console.error('Failed to delete flag:', error);
    } finally {
      setIsDeleting(false);
      setShowDeleteConfirm(false);
    }
  };

  const envColors = {
    dev: 'bg-green-100 text-green-800 border-green-200',
    staging: 'bg-yellow-100 text-yellow-800 border-yellow-200',
    prod: 'bg-red-100 text-red-800 border-red-200',
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden hover:shadow-md transition-shadow duration-200">
      <div className="p-5">
        <div className="flex items-start justify-between">
          <div className="flex-1 min-w-0">
            <div className="flex items-center space-x-3">
              <h3 className="text-lg font-semibold text-gray-900 truncate">{flag.key}</h3>
              <span
                className={`px-2.5 py-0.5 text-xs font-medium rounded-full border ${envColors[selectedEnv]}`}
              >
                {selectedEnv.toUpperCase()}
              </span>
            </div>
            {flag.description && (
              <p className="mt-1 text-sm text-gray-500 line-clamp-2">{flag.description}</p>
            )}
          </div>

          <div className="flex items-center space-x-3 ml-4">
            <button
              onClick={handleToggle}
              disabled={isUpdating}
              className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 ${
                currentRule?.enabled ? 'bg-indigo-600' : 'bg-gray-200'
              } ${isUpdating ? 'opacity-50 cursor-not-allowed' : ''}`}
            >
              <span
                className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                  currentRule?.enabled ? 'translate-x-5' : 'translate-x-0'
                }`}
              />
            </button>
          </div>
        </div>

        {currentRule && (
          <div className="mt-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-gray-700">Rollout</span>
              <span className="text-sm font-semibold text-indigo-600">
                {displayRollout}%
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="100"
              value={displayRollout}
              onChange={(e) => handleRolloutChange(parseInt(e.target.value))}
              onMouseUp={handleRolloutCommit}
              onTouchEnd={handleRolloutCommit}
              disabled={isUpdating}
              className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-indigo-600"
            />
            <div className="flex justify-between text-xs text-gray-400 mt-1">
              <span>0%</span>
              <span>50%</span>
              <span>100%</span>
            </div>
          </div>
        )}

        <div className="mt-4 flex items-center justify-between">
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
          >
            {isExpanded ? 'Hide Details' : 'Show Details'}
          </button>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => onViewAudit(flag)}
              className="p-2 text-gray-400 hover:text-indigo-600 rounded-lg hover:bg-indigo-50 transition-colors"
              title="View Audit Log"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </button>
            <button
              onClick={() => setShowDeleteConfirm(true)}
              className="p-2 text-gray-400 hover:text-red-600 rounded-lg hover:bg-red-50 transition-colors"
              title="Delete Flag"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                />
              </svg>
            </button>
          </div>
        </div>
      </div>

      {isExpanded && currentRule && (
        <div className="border-t border-gray-100 bg-gray-50 p-5">
          <AllowlistEditor
            flagKey={flag.key}
            env={selectedEnv}
            allowlist={currentRule.allowlist || []}
            onUpdate={onUpdate}
          />
        </div>
      )}

      {showDeleteConfirm && (
        <DeleteConfirmModal
          flagKey={flag.key}
          isDeleting={isDeleting}
          onConfirm={handleDelete}
          onCancel={() => setShowDeleteConfirm(false)}
        />
      )}
    </div>
  );
}

interface AllowlistEditorProps {
  flagKey: string;
  env: Environment;
  allowlist: string[];
  onUpdate: () => void;
}

function AllowlistEditor({ flagKey, env, allowlist, onUpdate }: AllowlistEditorProps) {
  const [newUserId, setNewUserId] = useState('');
  const [isUpdating, setIsUpdating] = useState(false);

  const handleAddUser = async () => {
    if (!newUserId.trim() || isUpdating) return;
    setIsUpdating(true);
    try {
      await updateFlagRule(flagKey, env, {
        allowlist: [...allowlist, newUserId.trim()],
      });
      setNewUserId('');
      onUpdate();
    } catch (error) {
      console.error('Failed to add user:', error);
    } finally {
      setIsUpdating(false);
    }
  };

  const handleRemoveUser = async (userId: string) => {
    if (isUpdating) return;
    setIsUpdating(true);
    try {
      await updateFlagRule(flagKey, env, {
        allowlist: allowlist.filter((id) => id !== userId),
      });
      onUpdate();
    } catch (error) {
      console.error('Failed to remove user:', error);
    } finally {
      setIsUpdating(false);
    }
  };

  return (
    <div>
      <h4 className="text-sm font-medium text-gray-700 mb-3">Allowlist (User IDs)</h4>
      <div className="flex space-x-2 mb-3">
        <input
          type="text"
          value={newUserId}
          onChange={(e) => setNewUserId(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleAddUser()}
          placeholder="Enter user ID"
          className="flex-1 px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
        />
        <button
          onClick={handleAddUser}
          disabled={!newUserId.trim() || isUpdating}
          className="px-4 py-2 text-sm font-medium text-white bg-indigo-600 rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          Add
        </button>
      </div>
      {allowlist.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          {allowlist.map((userId) => (
            <span
              key={userId}
              className="inline-flex items-center px-3 py-1 rounded-full text-sm bg-indigo-100 text-indigo-800"
            >
              {userId}
              <button
                onClick={() => handleRemoveUser(userId)}
                disabled={isUpdating}
                className="ml-2 text-indigo-600 hover:text-indigo-900"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </span>
          ))}
        </div>
      ) : (
        <p className="text-sm text-gray-400">No users in allowlist</p>
      )}
    </div>
  );
}

interface DeleteConfirmModalProps {
  flagKey: string;
  isDeleting: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

function DeleteConfirmModal({
  flagKey,
  isDeleting,
  onConfirm,
  onCancel,
}: DeleteConfirmModalProps) {
  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" onClick={onCancel} />
        <div className="relative bg-white rounded-xl shadow-xl max-w-md w-full p-6">
          <div className="flex items-center space-x-4">
            <div className="w-12 h-12 rounded-full bg-red-100 flex items-center justify-center">
              <svg
                className="w-6 h-6 text-red-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                />
              </svg>
            </div>
            <div>
              <h3 className="text-lg font-semibold text-gray-900">Delete Flag</h3>
              <p className="text-sm text-gray-500">
                Are you sure you want to delete <strong>{flagKey}</strong>? This action cannot be
                undone.
              </p>
            </div>
          </div>
          <div className="mt-6 flex justify-end space-x-3">
            <button
              onClick={onCancel}
              className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={onConfirm}
              disabled={isDeleting}
              className="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700 disabled:opacity-50 transition-colors"
            >
              {isDeleting ? 'Deleting...' : 'Delete'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
