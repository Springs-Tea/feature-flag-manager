'use client';

import { Environment } from '@/lib/api';

interface HeaderProps {
  selectedEnv: Environment;
  onEnvChange: (env: Environment) => void;
}

export default function Header({ selectedEnv, onEnvChange }: HeaderProps) {
  const environments: Environment[] = ['dev', 'staging', 'prod'];

  return (
    <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl flex items-center justify-center shadow-lg">
                <svg
                  className="w-6 h-6 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M3 21v-4m0 0V5a2 2 0 012-2h6.5l1 1H21l-3 6 3 6h-8.5l-1-1H5a2 2 0 00-2 2zm9-13.5V9"
                  />
                </svg>
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">Feature Flags</h1>
                <p className="text-xs text-gray-500">Management Console</p>
              </div>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <span className="text-sm font-medium text-gray-600">Environment:</span>
              <div className="flex bg-gray-100 rounded-lg p-1">
                {environments.map((env) => (
                  <button
                    key={env}
                    onClick={() => onEnvChange(env)}
                    className={`px-4 py-1.5 text-sm font-medium rounded-md transition-all duration-200 ${
                      selectedEnv === env
                        ? env === 'prod'
                          ? 'bg-red-500 text-white shadow-sm'
                          : env === 'staging'
                          ? 'bg-yellow-500 text-white shadow-sm'
                          : 'bg-green-500 text-white shadow-sm'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-gray-200'
                    }`}
                  >
                    {env.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
