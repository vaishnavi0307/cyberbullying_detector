import React from "react";

export default function LoadingOverlay({ visible, mainText = "Analyzing data...", subText = "", progress = null }) {
  if (!visible) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="max-w-lg w-full bg-white rounded-lg p-6 shadow-lg">
        <div className="flex items-start gap-4">
          <div className="flex-shrink-0">
            <div className="w-14 h-14 rounded-full flex items-center justify-center bg-gradient-to-br from-blue-500 to-indigo-600 animate-pulse">
              <svg className="w-8 h-8 text-white animate-spin" viewBox="0 0 24 24" fill="none">
                <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" strokeOpacity="0.25" />
                <path d="M22 12a10 10 0 0 1-10 10" stroke="currentColor" strokeWidth="4" strokeLinecap="round"/>
              </svg>
            </div>
          </div>
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900">{mainText}</h3>
            <p className="text-sm text-gray-600 mt-1">{subText}</p>

            {progress !== null && (
              <div className="mt-4">
                <div className="text-xs text-gray-500 mb-1">Progress</div>
                <div className="w-full bg-gray-200 rounded h-3 overflow-hidden">
                  <div className="h-3 rounded bg-gradient-to-r from-blue-500 to-indigo-600" style={{ width: `${Math.min(100, Math.max(0, progress))}%` }} />
                </div>
                <div className="mt-1 text-xs text-gray-500">{progress}%</div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
