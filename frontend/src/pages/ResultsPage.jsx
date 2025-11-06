import React from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";
import { Shield, Download, Home, CheckCircle, AlertTriangle } from "lucide-react";
import { toast } from "sonner";

const API = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

export default function ResultsPage({ analysisData }) {
  const navigate = useNavigate();

  if (!analysisData) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="bg-white p-8 rounded shadow max-w-md text-center">
          <h3 className="text-xl font-semibold mb-2">No Analysis Data</h3>
          <p className="text-sm text-gray-600 mb-4">Please upload and analyze dataset first.</p>
          <button onClick={() => navigate("/")} className="px-4 py-2 bg-blue-600 text-white rounded">Go to Upload</button>
        </div>
      </div>
    );
  }

  const getRiskColor = (score) => {
    if (score >= 80) return "#ef4444";
    if (score >= 60) return "#f97316";
    if (score >= 30) return "#eab308";
    return "#16a34a";
  };

  async function handleExportPDF() {
    try {
      toast("Generating PDF...", { type: "info" });
      const resp = await axios.post(`${API}/api/export-pdf`, analysisData, {
        responseType: "blob",
        timeout: 120000,
      });
      const url = window.URL.createObjectURL(new Blob([resp.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "cyberbullying_report.pdf");
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast("PDF downloaded", { type: "success" });
    } catch (err) {
      console.error(err);
      toast("PDF generation failed", { type: "error" });
    }
  }

  // Helper to render category lists (handles Direct Messages, Comments, Posts, Stories, Other)
  const renderCategory = (catKey, catInfo) => {
    return (
      <div key={catKey} className="p-4 rounded border bg-gradient-to-br from-blue-50 to-white">
        <h4 className="font-semibold">{catKey}</h4>
        <div className="mt-2 text-sm text-gray-600">
          <div className="flex justify-between"><span>Items:</span><span className="font-semibold">{catInfo.item_count}</span></div>
          <div className="flex justify-between mt-1"><span>Risk Level:</span><span className="font-semibold">{catInfo.risk_level}</span></div>
          <p className="mt-2 text-xs">{catInfo.summary}</p>
        </div>
      </div>
    );
  };

  return (
    <div className="max-w-7xl mx-auto py-10 px-4">
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-4">
          <Shield className="w-12 h-12 text-blue-600" />
          <div>
            <h1 className="text-3xl font-bold">Analysis Results</h1>
            <p className="text-gray-600">Comprehensive cyberbullying risk assessment</p>
          </div>
        </div>
        <div className="flex gap-3">
          <button onClick={() => navigate("/")} className="px-4 py-2 border rounded">New Analysis</button>
          <button onClick={handleExportPDF} className="px-4 py-2 bg-gradient-to-r from-blue-500 to-blue-600 text-white rounded flex items-center gap-2">
            <Download /> Export PDF
          </button>
        </div>
      </div>

      {/* Overall card */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="bg-white p-6 rounded shadow">
          <div className="flex justify-between items-center">
            <div>
              <h3 className="font-semibold">Overall Risk Assessment</h3>
              <p className="text-sm text-gray-500">Risk Score</p>
            </div>
            <div className="text-3xl font-bold" style={{ color: getRiskColor(analysisData.overall_risk_score) }}>
              {analysisData.overall_risk_score}/100
            </div>
          </div>
          <div className="mt-6 grid grid-cols-2 gap-4">
            <div>
              <p className="text-sm text-gray-500">Total Conversations</p>
              <p className="text-xl font-bold">{analysisData.total_conversations}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Total Messages</p>
              <p className="text-xl font-bold">{analysisData.total_messages}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">High Risk Conversations</p>
              <p className="text-xl font-bold text-red-600">{analysisData.high_risk_conversations}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Safe Conversations</p>
              <p className="text-xl font-bold text-green-600">{analysisData.total_conversations - analysisData.high_risk_conversations}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded shadow">
          <h3 className="font-semibold">Summary</h3>
          <p className="text-gray-700 mt-2">{analysisData.summary}</p>
          <div className="mt-4">
            <h4 className="font-semibold">Recommendations</h4>
            <ul className="mt-2 space-y-2">
              {analysisData.recommendations.map((r, i) => (
                <li key={i} className="flex items-start gap-3">
                  {analysisData.overall_risk_score >= 60 ? <AlertTriangle className="text-orange-500" /> : <CheckCircle className="text-green-500" />}
                  <span className="text-gray-700">{r}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      {/* Category Cards */}
      <div className="bg-white p-6 rounded shadow mb-6">
        <h3 className="font-semibold mb-4">Activity Categories Analyzed</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {analysisData.category_breakdown && Object.keys(analysisData.category_breakdown).length > 0 ? (
            Object.entries(analysisData.category_breakdown).map(([k, v]) => renderCategory(k, v))
          ) : (
            <div className="text-sm text-gray-500">No category breakdown returned.</div>
          )}
        </div>
      </div>

      {/* Detailed Conversations */}
      <div className="bg-white p-6 rounded shadow">
        <h3 className="font-semibold mb-4">Detailed Conversation & Activity Analysis</h3>
        <div className="space-y-3">
          {analysisData.conversations.map((conv, idx) => (
            <details key={idx} className="p-4 border rounded">
              <summary className="flex justify-between items-center">
                <div className="flex items-center gap-3">
                  <span className="font-semibold">{conv.participant}</span>
                  <span className="text-sm text-gray-500">{conv.conversation_type} • {conv.risk_level}</span>
                </div>
                <span className="text-sm text-gray-500">{conv.message_count} items</span>
              </summary>
              <div className="mt-3">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <p className="text-sm text-gray-500">Severity Score</p>
                    <div className="flex items-center gap-3">
                      <div className="h-2 rounded flex-1 bg-gray-200">
                        <div style={{ width: `${conv.avg_severity}%` }} className="h-2 rounded bg-gradient-to-r from-gray-900 to-gray-600"></div>
                      </div>
                      <div className="font-semibold" style={{ color: getRiskColor(conv.avg_severity) }}>{conv.avg_severity.toFixed(1)}</div>
                    </div>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Psychological Risk</p>
                    <div className="flex items-center gap-3">
                      <div className="h-2 rounded flex-1 bg-gray-200">
                        <div style={{ width: `${conv.avg_psychological_risk}%` }} className="h-2 rounded bg-gradient-to-r from-gray-900 to-gray-600"></div>
                      </div>
                      <div className="font-semibold" style={{ color: getRiskColor(conv.avg_psychological_risk) }}>{conv.avg_psychological_risk.toFixed(1)}</div>
                    </div>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Detected Patterns</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {conv.detected_patterns && conv.detected_patterns.length > 0 ? (
                        conv.detected_patterns.map((p, i2) => <span key={i2} className="text-xs px-2 py-1 border rounded">{p}</span>)
                      ) : <span className="text-xs text-gray-400">None</span>}
                    </div>
                  </div>
                </div>

                {conv.critical_messages && conv.critical_messages.length > 0 && (
                  <div className="mt-3">
                    <p className="text-sm text-gray-500">Critical Messages</p>
                    <div className="mt-2 space-y-2">
                      {conv.critical_messages.map((m, mi) => (
                        <div key={mi} className="bg-red-50 border border-red-200 rounded p-3">
                          <p className="font-medium">{m.sender}</p>
                          <p className="text-sm text-gray-600 mt-1">{m.text}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </details>
          ))}
        </div>
      </div>

      <div className="text-center text-sm text-gray-500 mt-8">
        <p>This analysis is provided for educational and monitoring purposes only. For serious concerns, consult qualified professionals.</p>
      </div>
    </div>
  );
}
