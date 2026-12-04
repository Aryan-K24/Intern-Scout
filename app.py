import os
import json
import socket
import urllib.parse
from datetime import datetime
from flask import Flask, render_template_string, jsonify, request, send_file
from database import (
    init_db, get_jobs, get_stats, update_job_status,
    export_to_excel, export_to_csv, get_connection
)
from agent_engine import run_scout_cycle
from scheduler import start_scheduler, get_schedule_settings, update_schedule_settings, is_scheduler_active

app = Flask(__name__)

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

LOCAL_IP = get_local_ip()
PORT = 5050

STUDIO_LIGHT_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>InternScout AI | Aryan Kulkarni — Paid Internship Agent</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script>
    tailwind.config = {
      theme: {
        extend: {
          colors: {
            brand: {
              50: '#EEF2FF',
              100: '#E0E7FF',
              500: '#6366F1',
              600: '#4F46E5',
              700: '#4338CA',
              800: '#3730A3',
              900: '#312E81'
            }
          },
          fontFamily: {
            sans: ['"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'sans-serif'],
            display: ['"Space Grotesk"', 'sans-serif'],
            mono: ['"JetBrains Mono"', '"IBM Plex Mono"', 'monospace']
          }
        }
      }
    }
  </script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
  <style>
    body {
      background-color: #F8FAFC;
      background-image: radial-gradient(#CBD5E1 1px, transparent 1px);
      background-size: 24px 24px;
      color: #0F172A;
    }
    .custom-scrollbar::-webkit-scrollbar { width: 6px; height: 6px; }
    .custom-scrollbar::-webkit-scrollbar-track { background: #F1F5F9; border-radius: 6px; }
    .custom-scrollbar::-webkit-scrollbar-thumb { background: #CBD5E1; border-radius: 6px; }
    .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: #94A3B8; }
    .card-shadow {
      box-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.05), 0 2px 6px -1px rgba(15, 23, 42, 0.03);
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .card-shadow:hover {
      transform: translateY(-2px);
      box-shadow: 0 12px 28px -4px rgba(79, 70, 229, 0.12), 0 4px 12px -2px rgba(15, 23, 42, 0.05);
      border-color: #C7D2FE;
    }
  </style>
</head>
<body class="min-h-screen flex flex-col font-sans selection:bg-brand-500 selection:text-white">

  <!-- Top Navigation Header -->
  <header class="sticky top-0 z-40 bg-white/95 backdrop-blur-md border-b border-slate-200/80 px-4 sm:px-8 py-3.5 shadow-sm">
    <div class="max-w-7xl mx-auto flex items-center justify-between gap-4">
      
      <!-- Identity -->
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-indigo-500 flex items-center justify-center shadow-md shadow-brand-500/20 text-white font-display font-bold text-base">
          IS
        </div>
        <div>
          <div class="flex items-center gap-2">
            <h1 class="text-base sm:text-lg font-bold text-slate-900 font-display tracking-tight flex items-center gap-1">
              InternScout <span class="text-brand-600">AI</span>
            </h1>
            <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
              <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span> AUTO-SCOUT ACTIVE
            </span>
          </div>
          <div class="flex items-center gap-2 text-xs text-slate-500 font-medium">
            <span class="text-slate-800 font-semibold">Aryan Kulkarni</span>
            <span>•</span>
            <span>RV University</span>
            <span>•</span>
            <span class="text-brand-600">Budget Buddy (Play Store) & Foundry</span>
          </div>
        </div>
      </div>

      <!-- Action Buttons -->
      <div class="flex items-center gap-2 sm:gap-3">
        <!-- Scout Trigger -->
        <button onclick="triggerScout()" id="scoutBtn" class="px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs sm:text-sm font-semibold transition flex items-center gap-2 shadow-sm shadow-brand-500/25">
          <i class="fa-solid fa-bolt text-brand-200"></i>
          <span class="hidden sm:inline">Scout Now</span>
        </button>

        <!-- Phone Access Modal -->
        <button onclick="openPhoneModal()" class="px-3 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs sm:text-sm font-medium border border-slate-200 transition flex items-center gap-1.5">
          <i class="fa-solid fa-mobile-screen-button text-brand-600"></i>
          <span class="hidden md:inline">Open on Phone</span>
        </button>

        <!-- Excel Export -->
        <a href="/api/export/excel" class="px-3.5 py-2 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-xs sm:text-sm font-semibold border border-emerald-200 transition flex items-center gap-1.5">
          <i class="fa-solid fa-file-excel text-emerald-600"></i>
          <span class="hidden md:inline">Download Excel</span>
        </a>
      </div>
    </div>
  </header>

  <!-- Main Content Container -->
  <main class="max-w-7xl mx-auto w-full px-4 sm:px-8 py-6 flex-1">

    <!-- Action Banner -->
    <div class="rounded-2xl bg-gradient-to-r from-brand-600 via-indigo-600 to-indigo-700 text-white p-5 sm:p-6 mb-6 shadow-md relative overflow-hidden">
      <div class="absolute -right-8 -bottom-8 opacity-10 text-9xl">
        <i class="fa-solid fa-rocket"></i>
      </div>
      <div class="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center gap-2 text-indigo-100 text-xs font-mono font-medium mb-1">
            <span class="px-2 py-0.5 rounded bg-white/20">SCHEDULED ENGINE</span>
            <span id="schedTimesDisplay">09:00 AM & 06:00 PM IST (15 Curated Roles/Day)</span>
          </div>
          <h2 class="text-lg sm:text-xl font-bold font-display tracking-tight text-white">
            Your Active Internship Feed
          </h2>
          <p class="text-xs sm:text-sm text-indigo-100 mt-1 max-w-2xl leading-relaxed">
            Applied and Rejected roles are <span class="font-semibold text-white">automatically filtered out</span> from this dashboard so you only see opportunities that are open for action.
          </p>
        </div>
        <div class="flex items-center gap-2 self-start md:self-auto shrink-0">
          <button onclick="openScheduleModal()" class="px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs font-semibold border border-white/20 backdrop-blur-sm transition flex items-center gap-1.5">
            <i class="fa-solid fa-clock"></i> Edit Times
          </button>
          <button onclick="toggleDailyBatch()" id="batchBtn" class="px-3.5 py-2 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 text-xs font-bold transition flex items-center gap-1.5 shadow-sm">
            <i class="fa-solid fa-fire text-slate-900"></i>
            <span>Daily 15 Digest</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Metrics Cards (Clickable Direct Category Switches) -->
    <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3.5 mb-6">
      <div onclick="setStatusFilter('Open')" id="cardStatOpen" class="p-4 rounded-2xl bg-white border-2 border-brand-600 card-shadow cursor-pointer transition hover:border-brand-600 group">
        <div class="flex items-center justify-between gap-1">
          <span class="text-xs font-mono uppercase font-bold text-brand-600 flex items-center gap-1.5">
            <span class="w-2 h-2 rounded-full bg-brand-600 animate-pulse"></span>
            New Roles
          </span>
          <span class="text-[10px] font-bold px-1.5 py-0.5 rounded-full bg-brand-50 text-brand-700 border border-brand-200">FEED</span>
        </div>
        <div class="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1.5 font-display" id="statOpen">-</div>
        <span class="text-[11px] text-slate-500 font-medium mt-1 block">Fresh to Review</span>
      </div>

      <div onclick="setStatusFilter('Pending Review')" id="cardStatPendingReview" class="p-4 rounded-2xl bg-white border border-slate-200 card-shadow cursor-pointer transition hover:border-amber-500 group">
        <span class="text-xs font-mono uppercase font-bold text-amber-600 flex items-center gap-1.5">
          <i class="fa-solid fa-hourglass-half text-amber-500"></i>
          Pending Review
        </span>
        <div class="text-2xl sm:text-3xl font-extrabold text-amber-600 mt-1.5 font-display" id="statPendingReview">-</div>
        <span class="text-[11px] text-slate-500 font-medium mt-1 block">Opened Links to Confirm</span>
      </div>

      <div onclick="setStatusFilter('Applied')" id="cardStatApplied" class="p-4 rounded-2xl bg-white border border-slate-200 card-shadow cursor-pointer transition hover:border-emerald-500 group">
        <span class="text-xs font-mono uppercase font-bold text-emerald-600 flex items-center gap-1.5">
          <i class="fa-solid fa-circle-check text-emerald-500"></i>
          Applied
        </span>
        <div class="text-2xl sm:text-3xl font-extrabold text-emerald-600 mt-1.5 font-display" id="statApplied">-</div>
        <span class="text-[11px] text-slate-500 font-medium mt-1 block">Confirmed Submissions</span>
      </div>

      <div onclick="setStatusFilter('Rejected')" id="cardStatRejected" class="p-4 rounded-2xl bg-white border border-slate-200 card-shadow cursor-pointer transition hover:border-rose-500 group">
        <span class="text-xs font-mono uppercase font-bold text-rose-600 flex items-center gap-1.5">
          <i class="fa-solid fa-ban text-rose-500"></i>
          Rejected
        </span>
        <div class="text-2xl sm:text-3xl font-extrabold text-rose-600 mt-1.5 font-display" id="statRejected">-</div>
        <span class="text-[11px] text-slate-500 font-medium mt-1 block">Dismissed / Closed</span>
      </div>

      <div onclick="setStatusFilter('All')" id="cardStatTotal" class="p-4 rounded-2xl bg-white border border-slate-200 card-shadow cursor-pointer transition hover:border-slate-500 group">
        <span class="text-xs font-mono uppercase font-bold text-slate-500 flex items-center gap-1.5">
          <i class="fa-solid fa-folder-open text-slate-400"></i>
          Total Scouted
        </span>
        <div class="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1.5 font-display" id="statTotal">-</div>
        <span class="text-[11px] text-slate-500 font-medium mt-1 block">Master Archive</span>
      </div>

      <div class="p-4 rounded-2xl bg-white border border-slate-200 card-shadow">
        <span class="text-xs font-mono uppercase font-bold text-slate-500 flex items-center gap-1.5">
          <i class="fa-solid fa-sparkles text-brand-500"></i>
          Avg Match
        </span>
        <div class="text-2xl sm:text-3xl font-extrabold text-brand-600 mt-1.5 font-display" id="statMatch">-</div>
        <span class="text-[11px] text-slate-500 font-medium mt-1 block">Profile Alignment</span>
      </div>
    </div>

    <!-- Filter & Search Toolbar -->
    <div class="bg-white p-3.5 rounded-2xl border border-slate-200 card-shadow mb-4">
      <div class="flex flex-col xl:flex-row items-stretch xl:items-center justify-between gap-3">
        
        <!-- Status Category Tabs (High Visibility) -->
        <div class="flex items-center gap-1 p-1 bg-slate-100 rounded-xl text-xs font-semibold overflow-x-auto">
          <button onclick="setStatusFilter('Open')" id="tabStatusOpen" class="px-3 py-2 rounded-lg bg-white text-slate-900 shadow-sm transition flex items-center gap-1.5 font-bold whitespace-nowrap">
            <span class="w-2 h-2 rounded-full bg-brand-600 animate-pulse"></span>
            <span>New</span>
            <span class="px-1.5 py-0.5 rounded-full bg-brand-100 text-brand-700 font-mono text-[10px]" id="tabBadgeOpen">-</span>
          </button>
          <button onclick="setStatusFilter('Pending Review')" id="tabStatusPendingReview" class="px-3 py-2 rounded-lg text-slate-600 hover:text-slate-900 transition flex items-center gap-1.5 whitespace-nowrap">
            <i class="fa-solid fa-hourglass-half text-amber-500 text-xs"></i>
            <span>Pending Review</span>
            <span class="px-1.5 py-0.5 rounded-full bg-amber-100 text-amber-700 font-mono text-[10px]" id="tabBadgePendingReview">-</span>
          </button>
          <button onclick="setStatusFilter('Applied')" id="tabStatusApplied" class="px-3 py-2 rounded-lg text-slate-600 hover:text-slate-900 transition flex items-center gap-1.5 whitespace-nowrap">
            <i class="fa-solid fa-circle-check text-emerald-600 text-xs"></i>
            <span>Applied</span>
            <span class="px-1.5 py-0.5 rounded-full bg-slate-200 text-slate-700 font-mono text-[10px]" id="tabBadgeApplied">-</span>
          </button>
          <button onclick="setStatusFilter('Rejected')" id="tabStatusRejected" class="px-3 py-2 rounded-lg text-slate-600 hover:text-slate-900 transition flex items-center gap-1.5 whitespace-nowrap">
            <i class="fa-solid fa-ban text-rose-500 text-xs"></i>
            <span>Rejected</span>
            <span class="px-1.5 py-0.5 rounded-full bg-slate-200 text-slate-700 font-mono text-[10px]" id="tabBadgeRejected">-</span>
          </button>
          <button onclick="setStatusFilter('All')" id="tabStatusAll" class="px-3 py-2 rounded-lg text-slate-600 hover:text-slate-900 transition flex items-center gap-1.5 whitespace-nowrap">
            <span>All</span>
          </button>
        </div>

        <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 flex-1 xl:justify-end">
          <!-- Region Tabs (Segmented Control) -->
          <div class="flex items-center gap-1 p-1 bg-slate-100 rounded-xl text-xs font-semibold shrink-0">
            <button onclick="setRegionFilter('All')" id="btnRegAll" class="px-2.5 py-1.5 rounded-lg bg-white text-slate-900 shadow-sm transition font-bold">
              All
            </button>
            <button onclick="setRegionFilter('India')" id="btnRegIndia" class="px-2.5 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 transition font-medium">
              🇮🇳 India
            </button>
            <button onclick="setRegionFilter('Abroad')" id="btnRegAbroad" class="px-2.5 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 transition font-medium">
              🌍 Abroad
            </button>
          </div>

          <!-- Accurate Multi-Word Search Bar -->
          <div class="relative flex-1 min-w-[200px] max-w-xs">
            <i class="fa-solid fa-magnifying-glass absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-xs"></i>
            <input type="text" id="searchInput" oninput="debounceSearch()" placeholder="Search skills, company, city, remote..." class="w-full pl-8 pr-7 py-1.5 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-900 placeholder-slate-400 focus:outline-none focus:border-brand-500 focus:bg-white transition">
            <button id="clearSearchBtn" onclick="clearSearch()" class="hidden absolute right-2 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 text-xs px-1" title="Clear search">
              <i class="fa-solid fa-xmark"></i>
            </button>
          </div>

          <!-- Sort Selector -->
          <div class="shrink-0">
            <select id="sortFilter" onchange="loadJobs()" class="w-full sm:w-auto bg-slate-50 border border-slate-200 text-xs text-slate-700 font-semibold rounded-xl px-3 py-1.5 focus:outline-none focus:border-brand-500 focus:bg-white shadow-sm">
              <option value="match" selected>Sort: Best Match</option>
              <option value="newest">Sort: Newest First</option>
              <option value="oldest">Sort: Oldest First</option>
            </select>
          </div>
        </div>

      </div>
    </div>

    <!-- Active Section Banner -->
    <div id="sectionBanner" class="mb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 px-4 rounded-xl bg-brand-50/70 border border-brand-200 text-xs text-brand-900 shadow-sm">
      <div class="flex items-center gap-2">
        <i class="fa-solid fa-sparkles text-brand-600 text-sm"></i>
        <span class="font-bold font-display text-sm text-slate-900" id="bannerTitle">New Opportunities</span>
        <span class="text-slate-600 font-medium" id="bannerSubtitle">• Clean feed: Only unapplied, non-rejected roles shown here.</span>
      </div>
      <div class="flex items-center gap-2 font-mono text-[11px] text-slate-600 font-semibold">
        <span id="bannerCount">Loading roles...</span>
      </div>
    </div>

    <!-- Jobs Grid -->
    <div id="jobsContainer" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
      <div class="col-span-full py-20 text-center text-slate-400 font-medium text-sm">
        <i class="fa-solid fa-circle-notch fa-spin text-2xl mb-2 text-brand-600"></i>
        <p>Loading curated paid opportunities...</p>
      </div>
    </div>

    <!-- Empty State -->
    <div id="emptyState" class="hidden text-center py-20">
      <div class="w-14 h-14 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto text-slate-400 text-xl mb-3 border border-slate-200" id="emptyIcon">
        <i class="fa-solid fa-check-double text-brand-600"></i>
      </div>
      <h3 class="text-base font-bold text-slate-800 font-display" id="emptyTitle">All caught up!</h3>
      <p class="text-xs text-slate-500 mt-1" id="emptySubtitle">No open applications in this view. Check the "Applied Tracker" or scout for more.</p>
    </div>

  </main>

  <!-- Redesigned Spacious Dossier Modal -->
  <div id="packetModal" class="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm hidden flex items-center justify-center p-3 sm:p-6">
    <div class="bg-white border border-slate-200 max-w-4xl w-full max-h-[92vh] rounded-3xl flex flex-col overflow-hidden shadow-2xl">
      
      <!-- Modal Header -->
      <div class="px-6 py-5 border-b border-slate-100 flex items-center justify-between bg-slate-50/80">
        <div>
          <div class="flex items-center gap-2">
            <span class="text-[11px] font-mono font-bold uppercase tracking-wider text-brand-600 px-2 py-0.5 rounded bg-brand-50 border border-brand-200" id="modalRoleType">Application Dossier</span>
            <span class="text-xs text-slate-500 font-medium" id="modalStipendHeader"></span>
          </div>
          <h3 class="text-lg sm:text-xl font-bold text-slate-900 truncate max-w-xl font-display mt-1" id="modalTitle">Role @ Company</h3>
        </div>
        <button onclick="closePacketModal()" class="w-9 h-9 rounded-xl bg-slate-200/80 hover:bg-slate-300 text-slate-600 flex items-center justify-center transition">
          <i class="fa-solid fa-xmark text-sm"></i>
        </button>
      </div>

      <!-- Segmented Tab Navigation inside Modal -->
      <div class="px-6 pt-3 bg-white border-b border-slate-200/80 flex items-center gap-2 overflow-x-auto">
        <button onclick="switchDossierTab('email')" id="tabBtnEmail" class="pb-3 px-3 border-b-2 border-brand-600 text-brand-600 font-bold text-xs sm:text-sm flex items-center gap-2 transition whitespace-nowrap">
          <i class="fa-solid fa-envelope text-brand-600"></i>
          <span>Gmail / Email Application</span>
        </button>
        <button onclick="switchDossierTab('letter')" id="tabBtnLetter" class="pb-3 px-3 border-b-2 border-transparent text-slate-500 hover:text-slate-800 font-semibold text-xs sm:text-sm flex items-center gap-2 transition whitespace-nowrap">
          <i class="fa-solid fa-file-lines text-slate-400"></i>
          <span>Motivation Letter</span>
        </button>
        <button onclick="switchDossierTab('answers')" id="tabBtnAnswers" class="pb-3 px-3 border-b-2 border-transparent text-slate-500 hover:text-slate-800 font-semibold text-xs sm:text-sm flex items-center gap-2 transition whitespace-nowrap">
          <i class="fa-solid fa-bolt text-amber-500"></i>
          <span>Pitch & Platform Answers</span>
        </button>
      </div>

      <!-- Modal Body -->
      <div class="p-6 sm:p-8 overflow-y-auto space-y-6 text-sm custom-scrollbar flex-1 bg-slate-50/50">
        
        <!-- TAB 1: GMAIL / EMAIL APPLICATION CONTENT -->
        <div id="tabContentEmail" class="space-y-5">
          <div class="bg-indigo-50/70 border border-brand-200 rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h4 class="font-bold text-slate-900 text-sm flex items-center gap-1.5 font-display">
                <i class="fa-brands fa-google text-red-500"></i> Direct Gmail Outreach Ready
              </h4>
              <p class="text-xs text-slate-600 mt-0.5">
                Features Budget Buddy on Play Store, Foundry, StreamAI, and College Workflow Automations.
              </p>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <button onclick="openDirectInGmail()" class="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-700 text-white font-bold text-xs transition flex items-center gap-1.5 shadow-sm">
                <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
                <span>Open in Gmail Draft</span>
              </button>
              <button onclick="copyEmailBody()" class="px-3.5 py-2 rounded-xl bg-white hover:bg-slate-100 text-slate-700 font-semibold text-xs border border-slate-200 transition shadow-sm flex items-center gap-1">
                <i class="fa-regular fa-copy text-brand-600"></i>
                <span id="emailCopyBadge">Copy Email</span>
              </button>
            </div>
          </div>

          <!-- Subject Line Bar -->
          <div class="bg-white border border-slate-200 rounded-2xl p-4 flex items-center justify-between gap-3 shadow-sm">
            <div class="flex items-center gap-2 overflow-hidden">
              <span class="text-xs font-mono font-bold text-slate-400 uppercase">Subject:</span>
              <span class="text-xs sm:text-sm font-semibold text-slate-900 truncate" id="emailSubjectLine"></span>
            </div>
            <button onclick="copyEmailSubject()" class="text-xs text-brand-600 hover:text-brand-700 font-semibold shrink-0">
              <span id="subjectCopyBadge">Copy Subject</span>
            </button>
          </div>

          <!-- Email Body Box -->
          <div class="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
            <pre class="font-sans text-xs sm:text-sm text-slate-700 whitespace-pre-wrap leading-relaxed custom-scrollbar max-h-96 overflow-y-auto" id="modalEmailBody"></pre>
          </div>
        </div>

        <!-- TAB 2: FORMAL LETTER OF MOTIVATION -->
        <div id="tabContentLetter" class="hidden space-y-4">
          <div class="flex items-center justify-between">
            <span class="text-xs text-slate-500 font-medium">Full formal letter adapted for this opportunity.</span>
            <button onclick="copyText('modalCoverLetter', 'coverCopyBadge')" class="px-3.5 py-1.5 rounded-xl bg-white hover:bg-slate-100 text-brand-600 font-semibold text-xs border border-slate-200 transition shadow-sm flex items-center gap-1">
              <i class="fa-regular fa-copy"></i> <span id="coverCopyBadge">Copy Letter</span>
            </button>
          </div>
          <div class="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
            <pre class="font-sans text-xs sm:text-sm text-slate-700 whitespace-pre-wrap leading-relaxed custom-scrollbar max-h-[500px] overflow-y-auto" id="modalCoverLetter"></pre>
          </div>
        </div>

        <!-- TAB 3: PLATFORM ANSWERS & PITCH -->
        <div id="tabContentAnswers" class="hidden space-y-5">
          <!-- 2-Sentence Pitch Box -->
          <div class="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
            <div class="flex items-center justify-between">
              <label class="font-bold text-slate-900 flex items-center gap-1.5 font-display text-sm">
                <i class="fa-solid fa-bolt text-amber-500"></i> Fast Tailored Pitch
              </label>
              <button onclick="copyText('modalPitch', 'pitchCopyBadge')" class="text-xs text-brand-600 hover:text-brand-700 font-semibold flex items-center gap-1">
                <i class="fa-regular fa-copy"></i> <span id="pitchCopyBadge">Copy Pitch</span>
              </button>
            </div>
            <div class="text-xs sm:text-sm text-slate-700 leading-relaxed whitespace-pre-line bg-slate-50 p-4 rounded-xl border border-slate-200/80" id="modalPitch"></div>
          </div>

          <!-- Screening Questions -->
          <div class="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
            <h4 class="font-bold text-slate-900 text-sm font-display flex items-center gap-1.5">
              <i class="fa-solid fa-circle-question text-brand-600"></i> Prepared Answers for Platform Application Fields
            </h4>
            
            <div class="p-4 rounded-xl bg-slate-50 border border-slate-200/80 space-y-1.5">
              <div class="flex items-center justify-between text-slate-600 font-bold text-xs">
                <span>"Why should we hire you?"</span>
                <button onclick="copyText('ansWhy', 'whyCopyBadge')" class="text-brand-600 hover:underline"><span id="whyCopyBadge">Copy</span></button>
              </div>
              <p class="text-slate-700 text-xs sm:text-sm leading-relaxed" id="ansWhy"></p>
            </div>

            <div class="p-4 rounded-xl bg-slate-50 border border-slate-200/80 space-y-1.5">
              <div class="flex items-center justify-between text-slate-600 font-bold text-xs">
                <span>"Describe a relevant project you built"</span>
                <button onclick="copyText('ansProj', 'projCopyBadge')" class="text-brand-600 hover:underline"><span id="projCopyBadge">Copy</span></button>
              </div>
              <p class="text-slate-700 text-xs sm:text-sm leading-relaxed" id="ansProj"></p>
            </div>
          </div>
        </div>

      </div>

      <!-- Modal Footer -->
      <div class="px-6 py-4 border-t border-slate-200 bg-white flex items-center justify-between">
        <span class="text-xs font-semibold text-slate-600" id="modalStipend"></span>
        <div class="flex items-center gap-2.5">
          <!-- Reject / Hide Button -->
          <button onclick="markRejectedFromModal()" class="px-3.5 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 text-xs sm:text-sm font-semibold transition border border-rose-200 shadow-sm flex items-center gap-1.5" title="Hide this opportunity">
            <i class="fa-solid fa-ban text-rose-500"></i>
            <span>Mark Rejected</span>
          </button>

          <!-- Mark Applied Button -->
          <button onclick="markAppliedFromModal()" class="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs sm:text-sm font-semibold transition border border-slate-200 shadow-sm">
            Mark Applied
          </button>
          
          <a id="modalApplyLink" href="#" target="_blank" rel="noopener noreferrer" onclick="onModalApplyClick()" class="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs sm:text-sm font-bold transition flex items-center gap-1.5 shadow-sm">
            <span>Open Application Portal</span>
            <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
          </a>
        </div>
      </div>
    </div>
  </div>

  <!-- Modal: Phone Connect & QR Code -->
  <div id="phoneModal" class="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm hidden flex items-center justify-center p-4">
    <div class="bg-white border border-slate-200 max-w-sm w-full rounded-2xl p-6 text-center shadow-2xl relative">
      <button onclick="closePhoneModal()" class="absolute right-4 top-4 w-7 h-7 rounded-lg bg-slate-100 text-slate-500 hover:text-slate-800 flex items-center justify-center">
        <i class="fa-solid fa-xmark text-sm"></i>
      </button>

      <div class="w-12 h-12 rounded-2xl bg-brand-50 border border-brand-200 text-brand-600 flex items-center justify-center mx-auto text-xl mb-3">
        <i class="fa-solid fa-qrcode"></i>
      </div>
      <h3 class="text-base font-bold text-slate-900 font-display">Open on Your Phone</h3>
      <p class="text-xs text-slate-500 mt-1 mb-4">Scan this QR code with your phone camera while connected to the same Wi-Fi:</p>

      <div class="bg-slate-50 p-3 rounded-2xl inline-block border border-slate-200 mx-auto mb-4">
        <img src="https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=http://{{ local_ip }}:{{ port }}" alt="Scan with Phone" class="w-40 h-40">
      </div>

      <div class="p-2.5 rounded-xl bg-slate-100 border border-slate-200 text-xs text-slate-800 font-mono select-all break-all">
        http://{{ local_ip }}:{{ port }}
      </div>
    </div>
  </div>

  <!-- Modal: Schedule Settings -->
  <div id="scheduleModal" class="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm hidden flex items-center justify-center p-4">
    <div class="bg-white border border-slate-200 max-w-sm w-full rounded-2xl p-6 shadow-2xl relative">
      <button onclick="closeScheduleModal()" class="absolute right-4 top-4 w-7 h-7 rounded-lg bg-slate-100 text-slate-500 hover:text-slate-800 flex items-center justify-center">
        <i class="fa-solid fa-xmark text-sm"></i>
      </button>

      <h3 class="text-base font-bold text-slate-900 mb-3 flex items-center gap-2 font-display">
        <i class="fa-solid fa-clock text-brand-600"></i> Configure Daily Scout
      </h3>

      <div class="space-y-3.5 text-xs">
        <div>
          <label class="text-slate-700 font-semibold mb-1 block">Slot 1 (Morning IST)</label>
          <input type="time" id="timeSlot1" class="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:border-brand-500 focus:bg-white">
        </div>
        <div>
          <label class="text-slate-700 font-semibold mb-1 block">Slot 2 (Evening IST)</label>
          <input type="time" id="timeSlot2" class="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:border-brand-500 focus:bg-white">
        </div>
        <div>
          <label class="text-slate-700 font-semibold mb-1 block">Daily Curated Batch Quota</label>
          <input type="number" id="quotaInput" min="5" max="30" class="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 font-medium focus:outline-none focus:border-brand-500 focus:bg-white">
        </div>
      </div>

      <div class="mt-5">
        <button onclick="saveScheduleSettings()" class="w-full py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-bold transition shadow-sm">
          Save Settings
        </button>
      </div>
    </div>
  </div>

  <!-- Toast Notification -->
  <div id="toast" class="fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl bg-slate-900 text-white text-xs shadow-2xl transform translate-y-20 opacity-0 transition-all duration-300 flex items-center gap-2.5 font-medium">
    <i class="fa-solid fa-circle-check text-emerald-400 text-sm"></i>
    <span id="toastMsg">Notification message</span>
  </div>

  <script>
    let currentRegion = 'All';
    let currentStatus = 'Open';
    let isDailyBatch = false;
    let cachedJobs = [];
    let activeModalJob = null;
    let searchTimeout = null;

    document.addEventListener('DOMContentLoaded', () => {
      loadStats();
      loadJobs();
      loadSchedule();
    });

    async function loadStats() {
      try {
        const res = await fetch('/api/stats');
        const data = await res.json();
        document.getElementById('statTotal').innerText = data.total;
        document.getElementById('statOpen').innerText = data.open_count;
        document.getElementById('statPendingReview').innerText = data.pending_review || 0;
        document.getElementById('statApplied').innerText = data.applied;
        document.getElementById('statRejected').innerText = data.rejected;
        document.getElementById('statMatch').innerText = data.avg_match_score + '%';

        // Update Tab Badges in toolbar
        if (document.getElementById('tabBadgeOpen')) {
          document.getElementById('tabBadgeOpen').innerText = data.open_count;
        }
        if (document.getElementById('tabBadgePendingReview')) {
          document.getElementById('tabBadgePendingReview').innerText = data.pending_review || 0;
        }
        if (document.getElementById('tabBadgeApplied')) {
          document.getElementById('tabBadgeApplied').innerText = data.applied;
        }
        if (document.getElementById('tabBadgeRejected')) {
          document.getElementById('tabBadgeRejected').innerText = data.rejected;
        }
      } catch (e) {
        console.error(e);
      }
    }

    function setStatusFilter(status) {
      currentStatus = status;

      // Default to Newest First when checking Pending Review, Applied, or Rejected so just-clicked roles appear on top
      const sortEl = document.getElementById('sortFilter');
      if (sortEl) {
        if (status === 'Pending Review' || status === 'Applied' || status === 'Rejected') {
          sortEl.value = 'newest';
        } else {
          sortEl.value = 'match';
        }
      }

      // Update Card Highlights
      const openCard = document.getElementById('cardStatOpen');
      const pendingCard = document.getElementById('cardStatPendingReview');
      const appliedCard = document.getElementById('cardStatApplied');
      const rejectedCard = document.getElementById('cardStatRejected');
      const totalCard = document.getElementById('cardStatTotal');

      [openCard, pendingCard, appliedCard, rejectedCard, totalCard].forEach(c => {
        if (!c) return;
        c.className = c.className
          .replace('border-2 border-brand-600', 'border border-slate-200')
          .replace('border-2 border-amber-500', 'border border-slate-200')
          .replace('border-2 border-emerald-600', 'border border-slate-200')
          .replace('border-2 border-rose-600', 'border border-slate-200')
          .replace('border-2 border-slate-500', 'border border-slate-200');
      });

      if (status === 'Open' && openCard) openCard.className = openCard.className.replace('border border-slate-200', 'border-2 border-brand-600');
      if (status === 'Pending Review' && pendingCard) pendingCard.className = pendingCard.className.replace('border border-slate-200', 'border-2 border-amber-500');
      if (status === 'Applied' && appliedCard) appliedCard.className = appliedCard.className.replace('border border-slate-200', 'border-2 border-emerald-600');
      if (status === 'Rejected' && rejectedCard) rejectedCard.className = rejectedCard.className.replace('border border-slate-200', 'border-2 border-rose-600');
      if (status === 'All' && totalCard) totalCard.className = totalCard.className.replace('border border-slate-200', 'border-2 border-slate-500');

      // Update Toolbar Tabs
      const activeTabClass = 'px-3 py-2 rounded-lg bg-white text-slate-900 shadow-sm transition flex items-center gap-1.5 font-bold whitespace-nowrap';
      const inactiveTabClass = 'px-3 py-2 rounded-lg text-slate-600 hover:text-slate-900 transition flex items-center gap-1.5 font-medium whitespace-nowrap';

      const tabOpen = document.getElementById('tabStatusOpen');
      const tabPending = document.getElementById('tabStatusPendingReview');
      const tabApplied = document.getElementById('tabStatusApplied');
      const tabRejected = document.getElementById('tabStatusRejected');
      const tabAll = document.getElementById('tabStatusAll');

      if (tabOpen) tabOpen.className = status === 'Open' ? activeTabClass : inactiveTabClass;
      if (tabPending) tabPending.className = status === 'Pending Review' ? activeTabClass : inactiveTabClass;
      if (tabApplied) tabApplied.className = status === 'Applied' ? activeTabClass : inactiveTabClass;
      if (tabRejected) tabRejected.className = status === 'Rejected' ? activeTabClass : inactiveTabClass;
      if (tabAll) tabAll.className = status === 'All' ? activeTabClass : inactiveTabClass;

      // Update Section Banner
      const banner = document.getElementById('sectionBanner');
      const bTitle = document.getElementById('bannerTitle');
      const bSub = document.getElementById('bannerSubtitle');

      if (status === 'Open') {
        banner.className = 'mb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 px-4 rounded-xl bg-brand-50/70 border border-brand-200 text-xs text-brand-900 shadow-sm';
        bTitle.innerText = 'New Opportunities Feed';
        bSub.innerText = '• Clean feed: Only fresh roles you have not opened, applied to, or rejected yet.';
      } else if (status === 'Pending Review') {
        banner.className = 'mb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 px-4 rounded-xl bg-amber-50/80 border border-amber-200 text-xs text-amber-950 shadow-sm';
        bTitle.innerText = 'Pending Review (Opened Links)';
        bSub.innerText = '• Links you clicked to inspect — confirm whether you Applied, Rejected, or want to move back to New.';
      } else if (status === 'Applied') {
        banner.className = 'mb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 px-4 rounded-xl bg-emerald-50/70 border border-emerald-200 text-xs text-emerald-900 shadow-sm';
        bTitle.innerText = 'Applied Applications Tracker';
        bSub.innerText = '• Confirmed applications you submitted. Mark Rejected if a company turns you down.';
      } else if (status === 'Rejected') {
        banner.className = 'mb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 px-4 rounded-xl bg-rose-50/70 border border-rose-200 text-xs text-rose-900 shadow-sm';
        bTitle.innerText = 'Rejected / Dismissed Roles';
        bSub.innerText = '• Roles you rejected. Permanently hidden from your New Opportunities feed.';
      } else {
        banner.className = 'mb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3.5 px-4 rounded-xl bg-slate-100 border border-slate-200 text-xs text-slate-800 shadow-sm';
        bTitle.innerText = 'Complete Archive Directory';
        bSub.innerText = '• Master directory across New, Pending Review, Applied, and Rejected roles.';
      }

      loadJobs();
    }

    async function loadJobs() {
      const searchInput = document.getElementById('searchInput');
      const search = searchInput ? searchInput.value : '';
      const clearBtn = document.getElementById('clearSearchBtn');
      if (clearBtn) {
        clearBtn.classList.toggle('hidden', !search.trim());
      }
      const sortEl = document.getElementById('sortFilter');
      const sort = sortEl ? sortEl.value : 'match';
      const limit = isDailyBatch ? 15 : 150;

      let url = `/api/jobs?region=${encodeURIComponent(currentRegion)}&status=${encodeURIComponent(currentStatus)}&sort=${encodeURIComponent(sort)}&limit=${limit}`;
      if (search) url += `&search=${encodeURIComponent(search)}`;

      try {
        const res = await fetch(url);
        cachedJobs = await res.json();
        renderJobs(cachedJobs);
      } catch (e) {
        console.error(e);
      }
    }

    function clearSearch() {
      const input = document.getElementById('searchInput');
      if (input) {
        input.value = '';
        loadJobs();
      }
    }

    function renderJobs(jobs) {
      const container = document.getElementById('jobsContainer');
      const empty = document.getElementById('emptyState');
      const bannerCount = document.getElementById('bannerCount');

      if (bannerCount) {
        bannerCount.innerText = `${jobs ? jobs.length : 0} positions`;
      }

      if (!jobs || jobs.length === 0) {
        container.innerHTML = '';
        empty.classList.remove('hidden');

        const eIcon = document.getElementById('emptyIcon');
        const eTitle = document.getElementById('emptyTitle');
        const eSub = document.getElementById('emptySubtitle');

        if (currentStatus === 'Open') {
          eIcon.innerHTML = '<i class="fa-solid fa-sparkles text-brand-600"></i>';
          eTitle.innerText = 'No matching New Opportunities!';
          eSub.innerText = 'Try adjusting your search keywords, or check Pending Review / Applied tabs.';
        } else if (currentStatus === 'Pending Review') {
          eIcon.innerHTML = '<i class="fa-solid fa-hourglass-half text-amber-500"></i>';
          eTitle.innerText = 'No roles pending review!';
          eSub.innerText = 'When you click "1-Click Apply" on an opportunity to inspect the portal, it moves here so you can confirm Applied, Rejected, or Move to New.';
        } else if (currentStatus === 'Applied') {
          eIcon.innerHTML = '<i class="fa-solid fa-circle-check text-emerald-600"></i>';
          eTitle.innerText = 'No confirmed applications yet!';
          eSub.innerText = 'Confirm your applications from "Pending Review" or mark them directly from a Dossier.';
        } else if (currentStatus === 'Rejected') {
          eIcon.innerHTML = '<i class="fa-solid fa-ban text-rose-500"></i>';
          eTitle.innerText = 'No rejected roles!';
          eSub.innerText = 'Roles you dismiss or reject will be stored here so they never clutter your new opportunities feed.';
        } else {
          eIcon.innerHTML = '<i class="fa-solid fa-folder-open text-slate-500"></i>';
          eTitle.innerText = 'No listings found';
          eSub.innerText = 'Try clearing your search query or switching regions.';
        }
        return;
      }
      empty.classList.add('hidden');

      container.innerHTML = jobs.map(job => {
        const isHighMatch = job.match_score >= 80;
        const matchBadgeClass = isHighMatch ? 
          'bg-emerald-50 text-emerald-700 border-emerald-200' : 
          'bg-indigo-50 text-indigo-700 border-indigo-200';

        const isAbroad = job.region === 'Abroad';
        const regionBadge = isAbroad ? 
          '<span class="text-[11px] font-mono font-semibold px-2.5 py-0.5 rounded-full bg-teal-50 text-teal-700 border border-teal-200">🌍 Abroad</span>' :
          '<span class="text-[11px] font-mono font-semibold px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">🇮🇳 India</span>';

        const displayPitch = (job.tailored_pitch || '').split('\\n\\n')[0];

        // Bottom Action buttons based on current active section:
        let bottomActions = '';
        if (currentStatus === 'Open') {
          bottomActions = `
            <div class="flex items-center gap-1.5">
              <button onclick="changeJobStatus(${job.id}, 'Rejected')" class="px-2.5 py-1.5 rounded-lg border border-slate-200 hover:border-rose-300 hover:bg-rose-50 text-slate-500 hover:text-rose-600 text-xs font-semibold transition flex items-center gap-1" title="Dismiss role (moves to Rejected section)">
                <i class="fa-solid fa-xmark text-[11px]"></i>
                <span>Reject</span>
              </button>
              <button onclick="openPacketModal(${job.id})" class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium transition text-xs border border-slate-200 flex items-center gap-1.5" title="View Gmail Email, Letter & Pitch">
                <i class="fa-solid fa-envelope-open-text text-brand-600"></i>
                <span>Dossier</span>
              </button>
            </div>
            <a href="${job.url}" target="_blank" rel="noopener noreferrer" onclick="handleOneClickApply(event, ${job.id})" class="px-3.5 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs transition flex items-center gap-1.5 shadow-sm shadow-brand-500/25">
              <span>1-Click Apply</span>
              <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
            </a>
          `;
        } else if (currentStatus === 'Pending Review') {
          bottomActions = `
            <div class="flex items-center gap-1.5 flex-wrap w-full justify-between">
              <div class="flex items-center gap-1.5 flex-wrap">
                <button onclick="changeJobStatus(${job.id}, 'Applied')" class="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition flex items-center gap-1 shadow-sm" title="Confirm you applied">
                  <i class="fa-solid fa-check text-[11px]"></i>
                  <span>Applied</span>
                </button>
                <button onclick="changeJobStatus(${job.id}, 'Rejected')" class="px-2.5 py-1.5 rounded-lg border border-slate-200 hover:border-rose-300 hover:bg-rose-50 text-slate-600 hover:text-rose-600 text-xs font-semibold transition flex items-center gap-1" title="Mark as rejected / not eligible">
                  <i class="fa-solid fa-xmark text-[11px]"></i>
                  <span>Rejected</span>
                </button>
                <button onclick="changeJobStatus(${job.id}, 'Discovered')" class="px-2.5 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-600 text-xs font-medium transition flex items-center gap-1" title="Move back to New Opportunities">
                  <i class="fa-solid fa-rotate-left text-[11px]"></i>
                  <span>To New</span>
                </button>
              </div>
              <div class="flex items-center gap-1.5">
                <button onclick="openPacketModal(${job.id})" class="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium transition text-xs border border-slate-200 flex items-center gap-1" title="View Dossier">
                  <i class="fa-solid fa-envelope-open-text text-brand-600"></i>
                  <span>Dossier</span>
                </button>
                <a href="${job.url}" target="_blank" rel="noopener noreferrer" class="px-2.5 py-1.5 rounded-lg bg-brand-50 hover:bg-brand-100 text-brand-700 font-semibold text-xs border border-brand-200 transition flex items-center gap-1" title="Re-open link">
                  <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
                </a>
              </div>
            </div>
          `;
        } else if (currentStatus === 'Applied') {
          bottomActions = `
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
              <i class="fa-solid fa-circle-check"></i> Applied
            </span>
            <div class="flex items-center gap-1.5 flex-wrap">
              <button onclick="changeJobStatus(${job.id}, 'Rejected')" class="px-2.5 py-1.5 rounded-lg border border-slate-200 hover:border-rose-300 hover:bg-rose-50 text-slate-500 hover:text-rose-600 text-xs font-semibold transition flex items-center gap-1" title="Mark as rejected (moves to Rejected section)">
                <i class="fa-solid fa-xmark text-[11px]"></i>
                <span>Rejected</span>
              </button>
              <button onclick="openPacketModal(${job.id})" class="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium transition text-xs border border-slate-200 flex items-center gap-1.5">
                <i class="fa-solid fa-envelope-open-text text-brand-600"></i>
                <span>Dossier</span>
              </button>
              <button onclick="changeJobStatus(${job.id}, 'Discovered')" class="px-2.5 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-600 text-xs font-medium transition flex items-center gap-1" title="Move back to New Opportunities">
                <i class="fa-solid fa-rotate-left text-[11px]"></i>
                <span>Move to New</span>
              </button>
            </div>
          `;
        } else if (currentStatus === 'Rejected') {
          bottomActions = `
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold bg-rose-50 text-rose-700 border border-rose-200">
              <i class="fa-solid fa-ban"></i> Rejected
            </span>
            <div class="flex items-center gap-2">
              <button onclick="openPacketModal(${job.id})" class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium transition text-xs border border-slate-200 flex items-center gap-1.5">
                <i class="fa-solid fa-envelope-open-text text-brand-600"></i>
                <span>Dossier</span>
              </button>
              <button onclick="changeJobStatus(${job.id}, 'Discovered')" class="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs transition flex items-center gap-1.5 shadow-sm">
                <i class="fa-solid fa-rotate-left text-[11px]"></i>
                <span>Restore to New</span>
              </button>
            </div>
          `;
        } else {
          bottomActions = `
            <select onchange="changeJobStatus(${job.id}, this.value)" class="text-xs font-medium rounded-lg px-2.5 py-1.5 border border-slate-200 bg-slate-50 focus:outline-none">
              <option value="Discovered" ${job.status === 'Discovered' ? 'selected' : ''}>Discovered (New)</option>
              <option value="Pending Review" ${job.status === 'Pending Review' ? 'selected' : ''}>Pending Review</option>
              <option value="Ready to Apply" ${job.status === 'Ready to Apply' ? 'selected' : ''}>Ready</option>
              <option value="Applied" ${job.status === 'Applied' ? 'selected' : ''}>Applied</option>
              <option value="Interviewing" ${job.status === 'Interviewing' ? 'selected' : ''}>Interviewing</option>
              <option value="Rejected" ${job.status === 'Rejected' ? 'selected' : ''}>Rejected</option>
            </select>
            <div class="flex items-center gap-2">
              <button onclick="openPacketModal(${job.id})" class="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium transition text-xs border border-slate-200 flex items-center gap-1.5">
                <i class="fa-solid fa-envelope-open-text text-brand-600"></i>
                <span>Dossier</span>
              </button>
              <a href="${job.url}" target="_blank" rel="noopener noreferrer" onclick="handleOneClickApply(event, ${job.id})" class="px-3 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs transition flex items-center gap-1 shadow-sm">
                <span>Apply</span>
                <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
              </a>
            </div>
          `;
        }

        return `
          <div class="rounded-2xl bg-white border border-slate-200 p-5 sm:p-6 flex flex-col justify-between card-shadow transition" id="job-card-${job.id}">
            <div>
              <!-- Top Row: Score & Tags -->
              <div class="flex items-center justify-between mb-3">
                <span class="text-xs font-mono font-bold px-2.5 py-0.5 rounded-full border ${matchBadgeClass} flex items-center gap-1">
                  <i class="fa-solid fa-sparkles text-[10px]"></i> ${job.match_score}% Match
                </span>
                <div class="flex items-center gap-1.5">
                  ${regionBadge}
                  <span class="text-[11px] font-mono font-medium text-slate-500 px-2 py-0.5 rounded-md bg-slate-100 border border-slate-200">
                    ${job.source}
                  </span>
                </div>
              </div>

              <!-- Job Title & Company -->
              <h3 class="font-bold text-base text-slate-900 font-display leading-snug line-clamp-1 hover:text-brand-600 transition cursor-pointer" onclick="openPacketModal(${job.id})">
                ${job.title}
              </h3>
              <p class="text-xs font-semibold text-slate-500 mt-1">${job.company}</p>

              <!-- Compensation & Location -->
              <div class="flex flex-wrap items-center gap-2 mt-3 text-xs">
                <span class="text-slate-600 flex items-center gap-1 font-medium bg-slate-50 px-2.5 py-1 rounded-md border border-slate-200/80">
                  <i class="fa-solid fa-location-dot text-slate-400 text-[11px]"></i>
                  ${job.location}
                </span>
                <span class="text-emerald-700 font-bold flex items-center gap-1 bg-emerald-50 px-2.5 py-1 rounded-md border border-emerald-200/80">
                  <i class="fa-solid fa-coins text-emerald-600 text-[11px]"></i>
                  ${job.stipend}
                </span>
              </div>

              <!-- Tailored Pitch Box -->
              <div class="mt-4 p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 text-xs text-slate-600 leading-relaxed line-clamp-3">
                <span class="font-bold text-slate-900">Tailored Hook:</span> ${displayPitch}
              </div>
            </div>

            <!-- Card Bottom Actions -->
            <div class="mt-5 pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
              ${bottomActions}
            </div>
          </div>
        `;
      }).join('');
    }

    function setRegionFilter(reg) {
      currentRegion = reg;
      const activeClass = 'px-3 py-1.5 rounded-lg bg-white text-slate-900 shadow-sm transition font-bold';
      const inactiveClass = 'px-3 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 transition font-medium';

      document.getElementById('btnRegAll').className = reg === 'All' ? activeClass : inactiveClass;
      document.getElementById('btnRegIndia').className = reg === 'India' ? activeClass : inactiveClass;
      document.getElementById('btnRegAbroad').className = reg === 'Abroad' ? activeClass : inactiveClass;
      loadJobs();
    }

    function toggleDailyBatch() {
      isDailyBatch = !isDailyBatch;
      const btn = document.getElementById('batchBtn');
      if (isDailyBatch) {
        btn.className = 'px-3.5 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold transition flex items-center gap-1.5 shadow-md';
        showToast('Viewing Top 15 Daily Curated Digest');
      } else {
        btn.className = 'px-3.5 py-2 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 text-xs font-bold transition flex items-center gap-1.5 shadow-sm';
        showToast('Viewing Full Directory');
      }
      loadJobs();
    }

    function debounceSearch() {
      clearTimeout(searchTimeout);
      searchTimeout = setTimeout(() => {
        loadJobs();
      }, 250);
    }

    async function changeJobStatus(id, newStatus) {
      await fetch('/api/jobs/' + id + '/status', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus })
      });
      await loadStats();

      if (currentStatus === 'Open') {
        if (newStatus === 'Pending Review') {
          showToast('⏳ Opened portal & moved to "Pending Review"!');
        } else if (newStatus === 'Applied') {
          showToast('✓ Moved to "Applied" tab!');
        } else if (newStatus === 'Rejected') {
          showToast('✕ Role rejected! Moved to "Rejected" tab.');
        } else {
          showToast(`Updated to "${newStatus}"`);
        }
      } else if (currentStatus === 'Pending Review') {
        if (newStatus === 'Applied') {
          showToast('✓ Confirmed Applied! Moved to "Applied" tab.');
        } else if (newStatus === 'Rejected') {
          showToast('✕ Marked Rejected! Moved to "Rejected" tab.');
        } else if (newStatus === 'Discovered' || newStatus === 'Open') {
          showToast('↩ Moved back to "New Opportunities"!');
        } else {
          showToast(`Updated to "${newStatus}"`);
        }
      } else if (currentStatus === 'Rejected' && (newStatus === 'Discovered' || newStatus === 'Open')) {
        showToast('↩ Restored role back to "New Opportunities"!');
      } else if (currentStatus === 'Applied' && newStatus === 'Rejected') {
        showToast('✕ Marked as Rejected! Moved to "Rejected" tab.');
      } else if (currentStatus === 'Applied' && (newStatus === 'Discovered' || newStatus === 'Open')) {
        showToast('↩ Moved role back to "New Opportunities"!');
      } else {
        showToast(`Updated to "${newStatus}"`);
      }
      loadJobs();
    }

    function copyToClipboard(text) {
      if (navigator.clipboard && window.isSecureContext) {
        return navigator.clipboard.writeText(text).catch(() => fallbackCopy(text));
      } else {
        fallbackCopy(text);
      }
    }

    function fallbackCopy(text) {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand('copy');
      } catch (e) {
        console.error(e);
      }
      document.body.removeChild(ta);
    }

    function handleOneClickApply(event, jobId) {
      const job = cachedJobs.find(j => j.id === jobId);
      if (!job) return;

      const clipText = `${job.tailored_pitch}\\n\\nPortfolio: https://aryankulkarni.vercel.app/\\nBudget Buddy (Play Store): https://play.google.com/store/apps/details?id=app.budgetbuddy.finance\\nFounder Companion (Foundry): https://founder-companion.vercel.app/\\nGitHub: https://github.com/Aryan-K24\\nLinkedIn: https://www.linkedin.com/in/aryan-kulkarni24/\\nContact: +91 9449537187 | kulkarni.aryan247@gmail.com`;
      copyToClipboard(clipText);

      changeJobStatus(jobId, 'Pending Review');
      showToast('Copied pitch & links! Moved to "Pending Review" to confirm after viewing.');
    }

    function openPacketModal(jobId) {
      const job = cachedJobs.find(j => j.id === jobId);
      if (!job) return;
      activeModalJob = job;

      document.getElementById('modalTitle').innerText = `${job.title} @ ${job.company}`;
      document.getElementById('modalRoleType').innerText = `${job.region} Opportunity • ${job.source}`;
      document.getElementById('modalStipendHeader').innerText = `• Compensation: ${job.stipend}`;
      document.getElementById('modalStipend').innerText = `Location: ${job.location} | Stipend: ${job.stipend}`;
      document.getElementById('modalApplyLink').href = job.url;

      const subject = `Application: ${job.title} — Aryan Kulkarni`;
      document.getElementById('emailSubjectLine').innerText = subject;
      document.getElementById('modalEmailBody').innerText = job.cold_email || "Email draft available upon request.";

      document.getElementById('modalCoverLetter').innerText = job.cover_letter;
      document.getElementById('modalPitch').innerText = job.tailored_pitch;

      let ansObj = {};
      try {
        ansObj = typeof job.answers === 'string' ? JSON.parse(job.answers) : job.answers;
      } catch (e) {}

      document.getElementById('ansWhy').innerText = ansObj.why_hire_you || "Available upon request.";
      document.getElementById('ansProj').innerText = ansObj.relevant_project || "Available upon request.";

      switchDossierTab('email');
      document.getElementById('packetModal').classList.remove('hidden');
    }

    function switchDossierTab(tab) {
      const btnEmail = document.getElementById('tabBtnEmail');
      const btnLetter = document.getElementById('tabBtnLetter');
      const btnAnswers = document.getElementById('tabBtnAnswers');

      const contentEmail = document.getElementById('tabContentEmail');
      const contentLetter = document.getElementById('tabContentLetter');
      const contentAnswers = document.getElementById('tabContentAnswers');

      const activeBtnClass = 'pb-3 px-3 border-b-2 border-brand-600 text-brand-600 font-bold text-xs sm:text-sm flex items-center gap-2 transition whitespace-nowrap';
      const inactiveBtnClass = 'pb-3 px-3 border-b-2 border-transparent text-slate-500 hover:text-slate-800 font-semibold text-xs sm:text-sm flex items-center gap-2 transition whitespace-nowrap';

      btnEmail.className = tab === 'email' ? activeBtnClass : inactiveBtnClass;
      btnLetter.className = tab === 'letter' ? activeBtnClass : inactiveBtnClass;
      btnAnswers.className = tab === 'answers' ? activeBtnClass : inactiveBtnClass;

      contentEmail.classList.toggle('hidden', tab !== 'email');
      contentLetter.classList.toggle('hidden', tab !== 'letter');
      contentAnswers.classList.toggle('hidden', tab !== 'answers');
    }

    function openDirectInGmail() {
      if (!activeModalJob) return;
      
      let toEmail = '';
      if (activeModalJob.url && activeModalJob.url.startsWith('mailto:')) {
        toEmail = activeModalJob.url.replace('mailto:', '').split('?')[0];
      }

      const subject = `Application: ${activeModalJob.title} — Aryan Kulkarni`;
      const body = activeModalJob.cold_email || '';

      const gmailUrl = `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(toEmail)}&su=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
      window.open(gmailUrl, '_blank');
      changeJobStatus(activeModalJob.id, 'Pending Review');
      closePacketModal();
      showToast('Opened Gmail draft & moved to "Pending Review" — confirm once sent!');
    }

    function copyEmailBody() {
      if (!activeModalJob) return;
      copyToClipboard(activeModalJob.cold_email || '');
      const badge = document.getElementById('emailCopyBadge');
      badge.innerText = 'Copied!';
      setTimeout(() => { badge.innerText = 'Copy Email'; }, 1500);
      showToast('Copied complete email draft with project links!');
    }

    function copyEmailSubject() {
      if (!activeModalJob) return;
      const subject = `Application: ${activeModalJob.title} — Aryan Kulkarni`;
      copyToClipboard(subject);
      const badge = document.getElementById('subjectCopyBadge');
      badge.innerText = 'Copied!';
      setTimeout(() => { badge.innerText = 'Copy Subject'; }, 1500);
      showToast('Copied subject line to clipboard!');
    }

    function closePacketModal() {
      document.getElementById('packetModal').classList.add('hidden');
      activeModalJob = null;
    }

    function copyText(elementId, badgeId) {
      const text = document.getElementById(elementId).innerText;
      copyToClipboard(text);
      const badge = document.getElementById(badgeId);
      const orig = badge.innerText;
      badge.innerText = 'Copied!';
      setTimeout(() => { badge.innerText = orig; }, 1500);
      showToast('Copied to clipboard');
    }

    function onModalApplyClick() {
      if (activeModalJob) {
        handleOneClickApply(null, activeModalJob.id);
      }
    }

    function markAppliedFromModal() {
      if (activeModalJob) {
        changeJobStatus(activeModalJob.id, 'Applied');
        closePacketModal();
      }
    }

    function markRejectedFromModal() {
      if (activeModalJob) {
        changeJobStatus(activeModalJob.id, 'Rejected');
        closePacketModal();
      }
    }

    async function triggerScout() {
      const btn = document.getElementById('scoutBtn');
      btn.disabled = true;
      btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Scouting...';

      showToast('Scouting Internshala, Unstop & Global repos...');
      try {
        const res = await fetch('/api/scout/trigger', { method: 'POST' });
        const data = await res.json();
        showToast(`Cycle complete: ${data.new_internships_added} new roles found!`);
        loadStats();
        loadJobs();
      } catch (e) {
        showToast('Error during scouting run');
      } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-bolt text-brand-200"></i> <span class="hidden sm:inline">Scout Now</span>';
      }
    }

    async function loadSchedule() {
      try {
        const res = await fetch('/api/schedule');
        const data = await res.json();
        document.getElementById('schedTimesDisplay').innerText = `${data.time_1} & ${data.time_2} IST (${data.quota} Roles/Day)`;
        document.getElementById('timeSlot1').value = data.time_1;
        document.getElementById('timeSlot2').value = data.time_2;
        document.getElementById('quotaInput').value = data.quota;
      } catch (e) {}
    }

    async function saveScheduleSettings() {
      const t1 = document.getElementById('timeSlot1').value;
      const t2 = document.getElementById('timeSlot2').value;
      const q = document.getElementById('quotaInput').value;

      await fetch('/api/schedule', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ time_1: t1, time_2: t2, quota: q })
      });

      closeScheduleModal();
      loadSchedule();
      showToast('Schedule settings updated');
    }

    function openPhoneModal() { document.getElementById('phoneModal').classList.remove('hidden'); }
    function closePhoneModal() { document.getElementById('phoneModal').classList.add('hidden'); }
    function openScheduleModal() { document.getElementById('scheduleModal').classList.remove('hidden'); }
    function closeScheduleModal() { document.getElementById('scheduleModal').classList.add('hidden'); }

    function showToast(msg) {
      const toast = document.getElementById('toast');
      document.getElementById('toastMsg').innerText = msg;
      toast.classList.remove('translate-y-20', 'opacity-0');
      setTimeout(() => {
        toast.classList.add('translate-y-20', 'opacity-0');
      }, 2500);
    }
  </script>
</body>
</html>
"""

@app.route("/")
@app.route("/api/index")
@app.route("/api/index.py")
def index():
    return render_template_string(STUDIO_LIGHT_TEMPLATE, local_ip=LOCAL_IP, port=PORT)

@app.route("/api/jobs")
@app.route("/api/index/api/jobs")
def api_jobs():
    region = request.args.get("region", "All")
    status = request.args.get("status", "Open")
    search = request.args.get("search", "")
    sort = request.args.get("sort", "match")
    limit = int(request.args.get("limit", 150))
    jobs = get_jobs(region=region, status=status, search=search, sort=sort, limit=limit)
    return jsonify(jobs)

@app.route("/api/stats")
@app.route("/api/index/api/stats")
def api_stats():
    return jsonify(get_stats())

@app.route("/api/jobs/<int:job_id>/status", methods=["POST"])
@app.route("/api/index/api/jobs/<int:job_id>/status", methods=["POST"])
def api_update_status(job_id):
    data = request.json or {}
    new_status = data.get("status", "Applied")
    notes = data.get("notes")
    update_job_status(job_id, new_status, notes)
    return jsonify({"status": "ok"})

@app.route("/api/scout/trigger", methods=["GET", "POST"])
@app.route("/api/index/api/scout/trigger", methods=["GET", "POST"])
def api_scout_trigger():
    summary = run_scout_cycle(quota=15)
    return jsonify(summary)

@app.route("/api/schedule", methods=["GET", "POST"])
@app.route("/api/index/api/schedule", methods=["GET", "POST"])
def api_schedule():
    if request.method == "POST":
        data = request.json or {}
        update_schedule_settings(
            time_1=data.get("time_1", "09:00"),
            time_2=data.get("time_2", "18:00"),
            quota=int(data.get("quota", 15))
        )
        return jsonify({"status": "ok"})
    return jsonify(get_schedule_settings())

@app.route("/api/export/excel")
@app.route("/api/index/api/export/excel")
def api_export_excel():
    path = export_to_excel()
    return send_file(path, as_attachment=True, download_name="Aryan_Kulkarni_Internships.xlsx")

@app.route("/api/export/csv")
@app.route("/api/index/api/export/csv")
def api_export_csv():
    path = export_to_csv()
    return send_file(path, as_attachment=True, download_name="Aryan_Kulkarni_Internships.csv")

if __name__ == "__main__":
    init_db()
    start_scheduler()
    print(f"============================================================")
    print(f"🚀 InternScout AI Server Online (Active Filtering & Rejection Support)")
    print(f"💻 Laptop URL:  http://localhost:{PORT}")
    print(f"📱 Phone URL:   http://{LOCAL_IP}:{PORT}")
    print(f"============================================================")
    app.run(host="0.0.0.0", port=PORT, debug=False)
