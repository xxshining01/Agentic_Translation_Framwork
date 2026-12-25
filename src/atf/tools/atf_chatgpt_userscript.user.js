// ==UserScript==
// @name         ATF ChatGPT Web Bridge
// @namespace    http://tampermonkey.net/
// @version      3.6
// @description  Connects ChatGPT Web UI to ATF: Full JSON Object & Array Extraction (No Nested-Array Shredding), Turn-Article Scoped Extraction, CodeMirror Recovery, Extended Thinking Wait, and Screen Wake Lock
// @author       ATF Team
// @match        https://chatgpt.com/*
// @match        https://*.chatgpt.com/*
// @match        https://chat.openai.com/*
// @match        https://*.openai.com/*
// @noframes
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @connect      localhost
// @run-at       document-end
// ==/UserScript==

(function () {
    'use strict';

    // ป้องกันไม่ให้ทำงานใน iframe (เช่น Cloudflare, Captcha, Analytics) โดยเด็ดขาด 100%
    if (window.top !== window.self) {
        return;
    }

    const BRIDGE_HOST = "http://127.0.0.1:8765";
    const POLL_INTERVAL_MS = 1000;
    let isProcessing = false;
    let isPaused = false;
    let currentTask = null;
    let currentTaskId = null;
    let currentTaskAction = null;
    let isNavigating = false;

    // --- Screen Wake Lock (ป้องกันเครื่องดับจอ / Screen Saver ขณะรัน) ---
    let screenWakeLock = null;
    async function requestScreenWakeLock() {
        try {
            if ('wakeLock' in navigator && !screenWakeLock) {
                screenWakeLock = await navigator.wakeLock.request('screen');
                screenWakeLock.addEventListener('release', () => {
                    screenWakeLock = null;
                    console.log("[ATF] 🛡️ Screen Wake Lock released.");
                });
                console.log("[ATF] 🛡️ Screen Wake Lock acquired (Screen Saver prevented).");
            }
        } catch (err) {
            console.warn("[ATF] Screen Wake Lock not supported or rejected:", err.message);
        }
    }

    document.addEventListener('visibilitychange', async () => {
        if (document.visibilityState === 'visible') {
            await requestScreenWakeLock();
        }
    });
    requestScreenWakeLock();

    // --- 1. UI Overlay (Status Widget) ---
    const badge = document.createElement("div");
    badge.id = "atf-bridge-widget";
    badge.style.position = "fixed";
    badge.style.bottom = "20px";
    badge.style.right = "20px";
    badge.style.zIndex = "99999";
    badge.style.padding = "10px 16px";
    badge.style.borderRadius = "12px";
    badge.style.backgroundColor = "rgba(24, 24, 27, 0.95)";
    badge.style.border = "1px solid rgba(255, 255, 255, 0.15)";
    badge.style.color = "#fff";
    badge.style.fontFamily = "system-ui, -apple-system, sans-serif";
    badge.style.fontSize = "13px";
    badge.style.boxShadow = "0 8px 32px rgba(0, 0, 0, 0.4)";
    badge.style.display = "flex";
    badge.style.alignItems = "center";
    badge.style.gap = "10px";
    badge.style.transition = "all 0.3s ease";

    badge.innerHTML = `
        <div id="atf-status-dot" style="width: 10px; height: 10px; border-radius: 50%; background-color: #888;"></div>
        <div style="display: flex; flex-direction: column;">
            <span style="font-weight: 600; font-size: 13px;">ATF Bridge v3.5 🛡️⚡</span>
            <span id="atf-status-text" style="font-size: 11px; color: #a1a1aa;">Connecting...</span>
        </div>
        <button id="atf-toggle-btn" style="margin-left: 8px; padding: 4px 8px; border-radius: 6px; border: none; background: rgba(255,255,255,0.1); color: #fff; cursor: pointer; font-size: 11px;">Pause</button>
        <button id="atf-reset-btn" style="margin-left: 4px; padding: 4px 8px; border-radius: 6px; border: none; background: rgba(239,68,68,0.3); color: #fff; cursor: pointer; font-size: 11px;">Reset</button>
    `;

    function ensureBadgeMounted() {
        if (!document.getElementById("atf-bridge-widget")) {
            if (document.body) {
                document.body.appendChild(badge);
                bindBadgeButtons();
            } else {
                window.addEventListener('DOMContentLoaded', () => {
                    if (!document.getElementById("atf-bridge-widget") && document.body) {
                        document.body.appendChild(badge);
                        bindBadgeButtons();
                    }
                });
            }
        }
    }

    function bindBadgeButtons() {
        const toggleBtn = document.getElementById("atf-toggle-btn");
        const resetBtn = document.getElementById("atf-reset-btn");

        if (toggleBtn && !toggleBtn.hasAttribute("data-atf-bound")) {
            toggleBtn.setAttribute("data-atf-bound", "true");
            toggleBtn.addEventListener("click", () => {
                isPaused = !isPaused;
                toggleBtn.textContent = isPaused ? "Resume" : "Pause";
                toggleBtn.style.background = isPaused ? "#ef4444" : "rgba(255,255,255,0.1)";
                updateStatus(isPaused ? "Paused by User" : "Ready", isPaused ? "#f59e0b" : "#22c55e");
            });
        }

        if (resetBtn && !resetBtn.hasAttribute("data-atf-bound")) {
            resetBtn.setAttribute("data-atf-bound", "true");
            resetBtn.addEventListener("click", () => {
                isProcessing = false;
                isNavigating = false;
                currentTask = null;
                currentTaskId = null;
                currentTaskAction = null;
                sessionStorage.removeItem("atf_pending_new_chat");
                sessionStorage.removeItem("atf_pending_task");
                updateStatus("Ready (Manually Reset)", "#22c55e");
                console.log("[ATF] Manually reset bridge state.");
            });
        }
    }

    ensureBadgeMounted();

    function updateStatus(text, dotColor = "#888") {
        ensureBadgeMounted();
        const sText = document.getElementById("atf-status-text");
        const sDot = document.getElementById("atf-status-dot");
        if (sText) sText.textContent = text;
        if (sDot) sDot.style.backgroundColor = dotColor;
    }

    // --- 2. HTTP Helper (GM_xmlhttpRequest) ---
    function sendHttpRequest(method, path, data = null) {
        return new Promise((resolve, reject) => {
            GM_xmlhttpRequest({
                method: method,
                url: `${BRIDGE_HOST}${path}`,
                headers: { "Content-Type": "application/json" },
                data: data ? JSON.stringify(data) : null,
                timeout: 15000,
                onload: (response) => {
                    try {
                        const json = JSON.parse(response.responseText);
                        resolve(json);
                    } catch (e) {
                        resolve(response.responseText);
                    }
                },
                onerror: (err) => reject(err),
                ontimeout: () => reject(new Error("Timeout"))
            });
        });
    }

    // --- 3. Strict Active DOM Inspection & JSON Extraction Helpers ---
    function isElementVisibleAndConnected(el) {
        if (!el || !el.isConnected || el.disabled) return false;
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    }

    function getConversationTurnCount() {
        const mainScope = document.querySelector('main') || document;
        return mainScope.querySelectorAll('article, div[data-testid^="conversation-turn-"], [data-message-author-role]').length;
    }

    function isUserPromptText(text) {
        if (!text) return false;
        const lower = text.trim().toLowerCase();
        return (
            lower.startsWith("### system instructions:") ||
            lower.startsWith("### task input:") ||
            lower.startsWith("you are an atf") ||
            lower.startsWith("you are the atf") ||
            lower.startsWith("you are an elite") ||
            lower.includes("=== dialogues to analyze in this batch ===") ||
            lower.includes("=== required output format ===")
        );
    }

    // ดึงรายการ Assistant Turn Containers ทั้งหมดในห้องปัจจุบันตามลำดับเวลา (เก่า -> ใหม่)
    // ยึดระดับ <article> / conversation-turn เป็นหลัก เพื่อครอบคลุมทั้งบล็อก Thinking + บล็อก </> JSON CodeMirror ใน Turn เดียวกัน
    function getAssistantTurnContainers() {
        const mainScope = document.querySelector('main') || document;
        const turnArticles = Array.from(mainScope.querySelectorAll('article, div[data-testid^="conversation-turn-"]'));
        if (turnArticles.length > 0) {
            const assistantArticles = turnArticles.filter(el => {
                if (!el.isConnected || el.closest('form')) return false;
                if (el.getAttribute('data-message-author-role') === 'user') return false;
                const hasUserRole = el.querySelector('[data-message-author-role="user"]') !== null;
                const hasAssistantRole = el.querySelector('[data-message-author-role="assistant"]') !== null;
                if (hasUserRole && !hasAssistantRole) return false;
                const raw = (el.innerText || "").trim();
                if (isUserPromptText(raw)) return false;
                return true;
            });
            if (assistantArticles.length > 0) {
                return assistantArticles;
            }
        }

        const explicitAssistant = Array.from(mainScope.querySelectorAll('[data-message-author-role="assistant"]'));
        return explicitAssistant.filter(el => el.isConnected && !el.closest('form'));
    }

    // สกัด JSON Object ({...}) หรือ JSON Array ([...]) จากข้อความดิบโดยไม่หั่นทำลายโครงสร้างซ้อนภายใน
    function extractJsonPayloadIfPresent(rawText) {
        if (!rawText) return "";
        let cleaned = rawText
            .replace(/&#x20;/g, " ")
            .replace(/&quot;/g, '"')
            .replace(/&amp;/g, "&")
            .replace(/&lt;/g, "<")
            .replace(/&gt;/g, ">")
            .replace(/\u00a0/g, " ")
            .replace(/\\\s*\r?\n/g, "\n")
            .trim();

        if (isUserPromptText(cleaned)) return "";

        // ล้างบรรทัดหัวข้อ Thinking ("กำลังคิด...", "คิดเป็นเวลา X วินาที") และป้ายกำกับกล่อง CodeMirror ("JSON", "คัดลอกโค้ด")
        cleaned = cleaned
            .replace(/^(?:กำลังคิด|คิดเป็นเวลา|thinking|thought for)[^\r\n]*\r?\n+/gim, "")
            .replace(/^(?:json|copy code|คัดลอกโค้ด|คัดลอก)\s*\r?\n+/gim, "")
            .trim();

        // 1. หากมี ```json ... ``` ให้ดึงเนื้อในก่อน
        const fenceMatch = cleaned.match(/```(?:json)?\s*([\s\S]*?)```/i);
        if (fenceMatch && fenceMatch[1]) {
            const inner = fenceMatch[1].trim();
            if (inner.startsWith("[") || inner.startsWith("{")) {
                return inner;
            }
        }

        const firstBraceIdx = cleaned.indexOf("{");
        const lastBraceIdx = cleaned.lastIndexOf("}");
        const firstBracketIdx = cleaned.indexOf("[");
        const lastBracketIdx = cleaned.lastIndexOf("]");

        // 2. กรณี Top-Level JSON Object ({ ... }) เช่น {"characters": {...}} หรือ {"Characters": {...}}
        // ต้องตรวจก่อน JSON Array เสมอ เพื่อไม่ให้ไปตัดเอา array ย่อย ("relationships": [{...}]) ข้างในมาแทนทั้งก้อน!
        if (
            firstBraceIdx !== -1 &&
            lastBraceIdx > firstBraceIdx &&
            (firstBracketIdx === -1 || firstBraceIdx < firstBracketIdx)
        ) {
            return cleaned.slice(firstBraceIdx, lastBraceIdx + 1).trim();
        }

        // 3. กรณี Top-Level JSON Array ([ { ... } ]) เช่น Triad หรือ Translation Batch
        const arrayStartMatch = cleaned.match(/\[\s*\{/);
        if (arrayStartMatch && lastBracketIdx > arrayStartMatch.index) {
            const candidate = cleaned.slice(arrayStartMatch.index, lastBracketIdx + 1).trim();
            if (
                candidate.includes('"csv_row"') ||
                candidate.includes('"id"') ||
                candidate.includes('"speaker"') ||
                candidate.includes('"alias"') ||
                candidate.includes('"canonical"')
            ) {
                return candidate;
            }
        }

        // 4. กรณีกล่อง </> JSON (CodeMirror Virtualization) เลื่อนลงล่างสุดจน '[' ด้านบนถูกซ่อนจาก DOM
        // ใช้เฉพาะกรณีที่เป็น JSON Array ของ Triad/Translation เท่านั้น (ไม่ใช้กับ {"characters": ...})
        if (
            lastBracketIdx !== -1 &&
            !cleaned.includes('"characters"') &&
            (cleaned.includes('"csv_row"') || cleaned.includes('"id"') || cleaned.includes('"speaker"'))
        ) {
            const objectMatches = cleaned.match(/\{[^{}]*"(?:csv_row|id|speaker)"[^{}]*\}/g);
            if (objectMatches && objectMatches.length > 0) {
                return "[\n" + objectMatches.join(",\n") + "\n]";
            }
        }

        return cleaned;
    }

    function isCompleteValidJson(text) {
        if (!text || text.length < 15) return false;
        const extracted = extractJsonPayloadIfPresent(text);
        const isArr = extracted.startsWith("[") && extracted.endsWith("]");
        const isObj = extracted.startsWith("{") && extracted.endsWith("}");
        if (!isArr && !isObj) return false;
        try {
            const parsed = JSON.parse(extracted);
            if (Array.isArray(parsed)) return parsed.length > 0;
            if (parsed && typeof parsed === "object") return Object.keys(parsed).length > 0;
            return false;
        } catch (e) {
            return false;
        }
    }

    // สกัดคำตอบจาก Assistant Turn Container
    function extractResponseFromTurnContainer(turnContainer) {
        if (!turnContainer || !turnContainer.isConnected) return "";

        // 1. ค้นหาจาก Code Block และ CodeMirror Widget (</> JSON) ภายใน Turn นี้ (จากท้ายสุดขึ้นบน)
        const codeBlocks = Array.from(turnContainer.querySelectorAll('pre code, pre, .cm-content, [class*="cm-content"], div[class*="code-block"] code, code'));
        for (let i = codeBlocks.length - 1; i >= 0; i--) {
            const cb = codeBlocks[i];
            if (!cb.isConnected || cb.closest('form') || cb.closest('#prompt-textarea')) continue;
            const rawCode = (cb.innerText || cb.textContent || "").trim();
            if (rawCode.length <= 20 || isUserPromptText(rawCode)) continue;
            const t = extractJsonPayloadIfPresent(rawCode);
            if (t.length > 20 && !isUserPromptText(t)) {
                return t;
            }
        }

        // 2. ค้นหาจาก Markdown / Prose ภายใน Turn นี้ (จากท้ายสุดขึ้นบน เพื่อข้ามบล็อก Thinking ด้านบน)
        const markdownEls = Array.from(turnContainer.querySelectorAll('.markdown, div[class*="markdown"], div.prose, div[class*="prose"]'));
        for (let i = markdownEls.length - 1; i >= 0; i--) {
            const el = markdownEls[i];
            if (!el.isConnected || el.closest('form') || el.closest('#prompt-textarea')) continue;
            const raw = (el.innerText || el.textContent || "").trim();
            if (!raw || raw.length <= 20 || isUserPromptText(raw)) continue;
            const t = extractJsonPayloadIfPresent(raw);
            if (!t || t.length <= 20) continue;
            if (/^(กำลังคิด|คิดเป็นเวลา|thinking|thought for)/i.test(t) && !t.includes("[") && !t.includes("{")) continue;
            return t;
        }

        // 3. Fallback: สกัดจาก innerText ของ Turn Container โดยตรง (รองรับทั้งกรณีที่มีหัวข้อ "คิดเป็นเวลา..." นำหน้า)
        const fullTurnText = (turnContainer.innerText || turnContainer.textContent || "").trim();
        if (fullTurnText.length > 20 && !isUserPromptText(fullTurnText)) {
            const extracted = extractJsonPayloadIfPresent(fullTurnText);
            if ((extracted.startsWith("[") || extracted.startsWith("{")) && extracted.length > 20) {
                return extracted;
            }
            if (
                extracted.length > 25 &&
                !extracted.includes("ChatGPT can make mistakes") &&
                !extracted.includes("ChatGPT อาจมีข้อผิดพลาด") &&
                !/^(กำลังคิด|คิดเป็นเวลา|thinking|thought for).*$/i.test(extracted)
            ) {
                return extracted;
            }
        }

        return "";
    }

    function getLatestAssistantResponse() {
        const assistantTurns = getAssistantTurnContainers();
        if (assistantTurns.length > 0) {
            // ตรวจสอบ Turn ล่าสุดก่อน หาก Turn ล่าสุดเป็น node ว่าง ให้ตรวจ node ก่อนหน้าในกรณีที่เพิ่งสร้าง
            const latestTurn = assistantTurns[assistantTurns.length - 1];
            const res = extractResponseFromTurnContainer(latestTurn);
            if (res && res.trim().length > 0) {
                return res.trim();
            }
            const parentArticle = latestTurn.closest('article, div[data-testid^="conversation-turn-"]');
            if (parentArticle && parentArticle !== latestTurn) {
                const parentRes = extractResponseFromTurnContainer(parentArticle);
                if (parentRes && parentRes.trim().length > 0) {
                    return parentRes.trim();
                }
            }
        }

        // Fallback: สแกนหาใน <article> ตัวสุดท้ายของ <main> ที่ไม่ใช่ของ User
        const mainScope = document.querySelector('main') || document;
        const allCandidateEls = Array.from(
            mainScope.querySelectorAll('.cm-content, [class*="cm-content"], pre code, pre, .markdown, div[class*="markdown"], div.prose, div[class*="prose"]')
        );
        for (let i = allCandidateEls.length - 1; i >= 0; i--) {
            const el = allCandidateEls[i];
            if (!el.isConnected || el.closest('form') || el.closest('#prompt-textarea') || el.closest('[data-message-author-role="user"]')) {
                continue;
            }
            // ดึงเฉพาะของ Turn ล่าสุดเท่านั้น (ห้ามข้ามไปดึงของ Turn เก่าก่อนหน้า User Turn ล่าสุด)
            const allUserTurns = Array.from(mainScope.querySelectorAll('[data-message-author-role="user"]'));
            if (allUserTurns.length > 0) {
                const lastUserTurn = allUserTurns[allUserTurns.length - 1];
                if (lastUserTurn.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_PRECEDING) {
                    break;
                }
            }
            const t = extractJsonPayloadIfPresent(el.innerText || el.textContent || "");
            if (t.length > 25 && !isUserPromptText(t)) {
                return t;
            }
        }

        return "";
    }

    function findPromptInput() {
        const selectors = [
            'main #prompt-textarea',
            '#prompt-textarea',
            'main div[contenteditable="true"]',
            'form div.ProseMirror[contenteditable="true"]',
            'form div[contenteditable="true"]',
            'main [role="textbox"]',
            'form textarea[data-id="root"]',
            'form textarea'
        ];
        for (const sel of selectors) {
            const elements = document.querySelectorAll(sel);
            for (const el of elements) {
                if (isElementVisibleAndConnected(el)) {
                    return el;
                }
            }
        }
        return null;
    }

    function getSendButton() {
        const composer = document.querySelector('main form') || document.querySelector('form') || document;
        const selectors = [
            'button[data-testid="send-button"]',
            'button[aria-label="Send prompt"]',
            'button[aria-label="ส่งข้อความ"]',
            'button[aria-label*="Send" i]',
            'button[aria-label*="ส่ง" i]',
            'button[data-testid*="send" i]',
            'button[data-testid="fruitjuice-send-button"]',
            'button[type="submit"]'
        ];
        for (const sel of selectors) {
            const btn = composer.querySelector(sel);
            if (btn && btn.isConnected) return btn;
        }
        return null;
    }

    async function waitForPromptInput(timeoutMs = 12000, autoRecover = true) {
        const start = Date.now();
        while (Date.now() - start < timeoutMs) {
            const el = findPromptInput();
            if (el) return el;

            // ปิด Modal/Popup กวนใจอัตโนมัติ
            const dialogBtns = document.querySelectorAll('div[role="dialog"] button, [role="alertdialog"] button');
            for (const b of dialogBtns) {
                if (b.getAttribute('data-testid') === 'send-button') continue;
                const bText = (b.innerText || b.getAttribute('aria-label') || "").trim().toLowerCase();
                if (bText === "ตกลง" || bText === "ok" || bText.includes("stay") || bText.includes("close") || bText.includes("dismiss") || bText.includes("not now") || bText.includes("ปิด")) {
                    try { b.click(); } catch (e) { }
                }
            }

            if (autoRecover && hasContextLimitBanner()) {
                console.warn("[ATF Bridge] Context limit detected while waiting for input! Opening clean New Chat...");
                updateStatus("Context Full! Opening New Chat...", "#f59e0b");
                await triggerNewChat();
                const recoveredInput = await waitForPromptInput(8000, false);
                if (recoveredInput) return recoveredInput;
            }

            await new Promise(r => setTimeout(r, 250));
        }
        return null;
    }

    function isGenerating() {
        const stopBtn = document.querySelector('button[data-testid="stop-button"]') ||
            document.querySelector('button[aria-label="Stop generating"]') ||
            document.querySelector('button[aria-label="Stop streaming"]') ||
            document.querySelector('button[aria-label="Stop"]') ||
            document.querySelector('button[aria-label*="Stop" i]') ||
            document.querySelector('button[aria-label*="หยุด" i]') ||
            document.querySelector('button[data-testid*="stop" i]');
        if (stopBtn && isElementVisibleAndConnected(stopBtn)) return true;

        const isStreaming = document.querySelector('.result-streaming, [data-state="streaming"]') !== null;
        if (isStreaming) return true;

        // ตรวจจับโหมดกำลังคิด (Thinking Mode: "กำลังคิด..." / "Thinking...") เฉพาะเมื่อยังไม่มีผลลัพธ์ JSON และยังไม่มีคำว่า "คิดเป็นเวลา"
        const assistantTurns = getAssistantTurnContainers();
        if (assistantTurns.length > 0) {
            const latestTurn = assistantTurns[assistantTurns.length - 1];
            const turnText = (latestTurn.innerText || "").trim();
            if (
                (turnText.includes("กำลังคิด") || turnText.toLowerCase().includes("thinking")) &&
                !turnText.includes("[") &&
                !turnText.includes("{") &&
                !turnText.includes("คิดเป็นเวลา") &&
                !turnText.toLowerCase().includes("thought for")
            ) {
                return true;
            }
        }

        return false;
    }

    function hasContextLimitBanner() {
        const banners = document.querySelectorAll('main div, [role="alert"], div[class*="banner"], div[class*="notice"]');
        for (const b of banners) {
            if (!b.isConnected) continue;
            const text = (b.innerText || "").toLowerCase();
            if ((text.includes("หน้าต่างบริบทเต็มแล้ว") || text.includes("บริบทเต็มแล้ว") || text.includes("context window is full") || text.includes("เริ่มแชตใหม่พร้อมบทสรุป")) &&
                (text.includes("แชตใหม่") || text.includes("แชทใหม่") || text.includes("new chat") || text.includes("อัปเกรด") || text.includes("plus"))) {
                return b;
            }
        }
        return null;
    }

    function checkChatLimitWarning() {
        if (hasContextLimitBanner() !== null) {
            return true;
        }

        const limitKeywords = [
            "reached the message limit",
            "reached your limit",
            "start a new chat to continue",
            "conversation is too long",
            "you've hit the limit",
            "คุณถึงขีดจำกัดแล้ว",
            "เริ่มการแชทใหม่เพื่อดำเนินการต่อ",
            "เริ่มแชตใหม่เพื่อดำเนินการต่อ",
            "try again after",
            "too many requests",
            "usage cap"
        ];

        const alerts = document.querySelectorAll('main [role="alert"], [role="dialog"] [role="alert"], main div[class*="banner"], main div[class*="error"], main div[class*="warning"]');
        for (const el of alerts) {
            if (!el.isConnected) continue;
            const t = (el.innerText || "").toLowerCase();
            if (limitKeywords.some(kw => t.includes(kw)) && !t.includes("แชทต่อด้วยข้อความ") && !t.includes("text only")) {
                return true;
            }
        }

        return false;
    }

    // ข้อความล็อกบัญชี เช่น "เรากำลังตรวจสอบสั้นๆ ... ลองอีกครั้งใน 29 นาที" / "try again in 2 hours"
    const LOCK_LEAD = "(?:ลอง(?:ใหม่)?อีกครั้ง(?:ใน|หลังจาก|หลัง)?|try again (?:in|after|at))\\s*";
    // "ลองอีกครั้งใน 29 นาที" / "try again in 2 hours"
    const LOCK_WAIT_RE = new RegExp(LOCK_LEAD + "(\\d+)\\s*(นาที|ชั่วโมง|minutes?|mins?|hours?|hrs?)", "i");
    // "ลองอีกครั้งหลัง 08:54" / "try again after 8:54 PM" (เวลาบนนาฬิกาเครื่องนี้)
    const LOCK_CLOCK_RE = new RegExp(LOCK_LEAD + "(\\d{1,2})[:.](\\d{2})\\s*(AM|PM|น\\.)?", "i");

    function lockWaitMinutes(text, now = new Date()) {
        const m = text.match(LOCK_WAIT_RE);
        if (m) {
            const n = parseInt(m[1], 10);
            return /ชั่วโมง|hour|hr/i.test(m[2]) ? n * 60 : n;
        }
        const c = text.match(LOCK_CLOCK_RE);
        if (!c) return null;
        let h = parseInt(c[1], 10);
        const ap = (c[3] || "").toUpperCase();
        if (ap === "PM" && h < 12) h += 12;
        if (ap === "AM" && h === 12) h = 0;
        const t = new Date(now);
        t.setHours(h, parseInt(c[2], 10), 0, 0);
        if (t <= now) t.setDate(t.getDate() + 1);  // เวลาที่ผ่านไปแล้ว = พรุ่งนี้
        return Math.ceil((t - now) / 60000);
    }

    function findLockMessage() {
        // ไม่อ่านในบทสนทนาหรือกล่องพิมพ์: บทเกมที่ส่งไปแปลอาจมีคำว่า "try again in 5 minutes"
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
            if (!/ลอง(?:ใหม่)?อีกครั้ง|try again/i.test(node.nodeValue || "")) continue;
            let el = node.parentElement;
            if (!el || el.closest('[data-message-author-role], article, [contenteditable="true"], textarea')) continue;
            for (let i = 0; el && i < 4; i++, el = el.parentElement) {
                const minutes = lockWaitMinutes(el.innerText || "");
                if (minutes !== null) {
                    return { text: el.innerText.trim().slice(0, 300), minutes: minutes };
                }
            }
        }
        return null;
    }

    function checkAccountRateLimit() {
        const lock = findLockMessage();
        if (lock) return { isRateLimited: true, reason: lock.text, waitMinutes: lock.minutes };
        const activeContainers = document.querySelectorAll('main [role="alert"], [role="dialog"], div[data-testid*="modal"], main div[class*="banner"], main div[class*="error"], main div[class*="notice"]');
        const accountLimitKeywords = [
            "try again after",
            "try again in",
            "ลองใหม่อีกครั้งหลังจาก",
            "ลองอีกครั้งใน",
            "เรากำลังตรวจสอบ",
            "too many requests",
            "you've reached your limit",
            "you have reached your limit",
            "reached your limit",
            "คุณถึงขีดจำกัดแล้ว",
            "reached your free usage limit",
            "reached the free usage limit"
        ];

        for (const el of activeContainers) {
            if (!el.isConnected) continue;
            const t = (el.innerText || "").toLowerCase();
            for (const kw of accountLimitKeywords) {
                if (t.includes(kw)) {
                    return { isRateLimited: true, reason: el.innerText.trim() };
                }
            }
        }

        const sendBtn = getSendButton();
        if (sendBtn && (sendBtn.disabled || sendBtn.getAttribute("aria-disabled") === "true")) {
            const footerAlerts = document.querySelectorAll('main footer [role="alert"], main footer div[class*="banner"]');
            for (const el of footerAlerts) {
                const footerText = (el.innerText || "").toLowerCase();
                for (const kw of accountLimitKeywords) {
                    if (footerText.includes(kw)) {
                        return { isRateLimited: true, reason: "Send button disabled by limit banner: " + el.innerText.trim() };
                    }
                }
            }
        }

        return { isRateLimited: false, reason: "" };
    }

    function clearAttachmentChips() {
        try {
            const composer = document.querySelector('main form') ||
                document.querySelector('#prompt-textarea')?.closest('form') ||
                document.querySelector('main footer');
            if (!composer) return;

            const removeSelectors = [
                'button[aria-label*="Remove" i]',
                'button[aria-label*="ลบ" i]',
                'button[data-testid*="remove" i]',
                'div[data-testid*="attachment"] button',
                'div[class*="attachment"] button',
                '.attachment-chip button'
            ];
            for (const sel of removeSelectors) {
                const btns = composer.querySelectorAll(sel);
                for (const b of btns) {
                    const label = (b.getAttribute('aria-label') || b.textContent || '').toLowerCase();
                    if (label.includes('remove') || label.includes('ลบ') || label.includes('file') || label.includes('ไฟล์')) {
                        console.log("[ATF Bridge] Found and clearing stale file attachment chip:", b);
                        b.click();
                    }
                }
            }
        } catch (e) {
            console.warn("[ATF Bridge] Error clearing attachment chips:", e);
        }
    }

    // --- 4. Strict New Chat Isolation (ป้องกันการคลิกแบนเนอร์ใน main และประวัติแชตเก่าใน Sidebar 100%) ---
    function findGenuineNewChatButton() {
        // ค้นหาเฉพาะปุ่มที่มี data-testid สำหรับสร้างแชตใหม่ หรือลิงก์ href="/" เท่านั้น (ไม่ใช้การเดาจากข้อความเพื่อป้องกันการไปโดนรายชื่อแชตเก่าใน Sidebar)
        const specificSelectors = [
            'a[data-testid="create-new-chat-button"]',
            'button[data-testid="create-new-chat-button"]',
            'a[data-testid="new-chat-button"]',
            'button[data-testid="new-chat-button"]',
            'header a[data-testid*="new-chat"]',
            'header button[data-testid*="new-chat"]',
            'header a[href="/"]',
            'nav a[href="/"]'
        ];
        for (const sel of specificSelectors) {
            const elements = document.querySelectorAll(sel);
            for (const el of elements) {
                if (!el || !el.isConnected) continue;
                if (el.closest('main, [role="alert"], [role="dialog"], div[class*="banner"], [data-testid*="history"], ol, ul')) continue;
                const href = el.getAttribute('href') || "";
                if (href.startsWith('/c/') || href.startsWith('/g/')) continue;
                return el;
            }
        }
        return null;
    }

    function savePendingTaskForHardNavigation() {
        if (currentTask) {
            try {
                sessionStorage.setItem("atf_pending_task", JSON.stringify(currentTask));
            } catch (e) { }
        } else if (currentTaskAction === "new_chat" && currentTaskId) {
            sessionStorage.setItem("atf_pending_new_chat", currentTaskId);
        }
    }

    async function triggerNewChat() {
        updateStatus("Opening New Chat...", "#f59e0b");

        if (!window.location.pathname.startsWith('/c/') && getConversationTurnCount() === 0 && !hasContextLimitBanner()) {
            const existingInput = findPromptInput();
            if (existingInput) {
                clearAttachmentChips();
                clearPromptInput(existingInput);
                console.log("[ATF Bridge] Already in a clean, empty New Chat room.");
                updateStatus("New Chat Ready", "#22c55e");
                return;
            }
        }

        const oldUrl = window.location.pathname;
        const genuineNewChatBtn = findGenuineNewChatButton();

        if (genuineNewChatBtn) {
            try {
                genuineNewChatBtn.click();
                console.log("[ATF Bridge] Clicked genuine New Chat button outside main:", genuineNewChatBtn);
            } catch (e) { }
        }

        // ใช้เวลาจริง (Wall-Clock Time สูงสุด 2.5 วินาที) แทนการนับรอบ เพื่อไม่ให้ค้าง 40 วินาทีเมื่อแท็บอยู่เบื้องหลัง (Chrome Background Tab Throttling)
        let transitionComplete = false;
        const navWaitStart = Date.now();
        while (Date.now() - navWaitStart < 2500) {
            await new Promise(r => setTimeout(r, 150));
            const isCleanUrl = !window.location.pathname.startsWith('/c/');
            const turnsCleared = getConversationTurnCount() === 0;
            const noLimitBanner = !hasContextLimitBanner();
            const currentInput = findPromptInput();

            if (isCleanUrl && turnsCleared && noLimitBanner && currentInput) {
                transitionComplete = true;
                break;
            }
        }

        if (!transitionComplete || window.location.pathname.startsWith('/c/') || getConversationTurnCount() > 0) {
            console.warn(`[ATF Bridge] SPA New Chat transition incomplete (URL: ${window.location.pathname}, Turns: ${getConversationTurnCount()}). Force navigating to https://chatgpt.com/`);
            updateStatus("Force loading clean New Chat...", "#f59e0b");
            isNavigating = true;
            savePendingTaskForHardNavigation();
            window.location.href = "https://chatgpt.com/";
            await new Promise(r => setTimeout(r, 12000));
            throw new Error("NAVIGATION_IN_PROGRESS");
        }

        await new Promise(r => setTimeout(r, 250));
        clearAttachmentChips();

        const freshInput = await waitForPromptInput(8000, false);
        if (!freshInput) {
            isNavigating = true;
            savePendingTaskForHardNavigation();
            window.location.href = "https://chatgpt.com/";
            await new Promise(r => setTimeout(r, 12000));
            throw new Error("NAVIGATION_IN_PROGRESS");
        }

        clearPromptInput(freshInput);
        await new Promise(r => setTimeout(r, 150));
        console.log(`[ATF Bridge] ✅ Clean New Chat verified! (Old URL: ${oldUrl} -> New URL: ${window.location.pathname}, Turns: ${getConversationTurnCount()})`);
        updateStatus("New Chat Ready", "#22c55e");
    }

    function clearPromptInput(inputEl) {
        if (!inputEl || !inputEl.isConnected) return;
        inputEl.focus();
        if (inputEl.textContent && inputEl.textContent.trim().length > 0) {
            try {
                document.execCommand('selectAll', false, null);
                document.execCommand('delete', false, null);
            } catch (e) { }
        }

        if (inputEl.tagName && inputEl.tagName.toLowerCase() === 'textarea') {
            inputEl.value = '';
        }
        inputEl.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
        inputEl.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
    }

    // --- 5. Strict Current-Room Prompt Injection ---
    async function setPromptAndSend(promptText) {
        clearAttachmentChips();

        if (hasContextLimitBanner()) {
            console.warn("[ATF Bridge] Context Limit Banner detected before sending! Switching to clean New Chat...");
            updateStatus("Context Full! Switching to New Chat...", "#f59e0b");
            await triggerNewChat();
        }

        let inputEl = await waitForPromptInput(8000);
        if (!inputEl || !inputEl.isConnected) {
            console.warn("[ATF Bridge] Prompt textarea missing or disconnected. Attempting Emergency New Chat recovery...");
            updateStatus("Input missing! Emergency New Chat...", "#f59e0b");
            await triggerNewChat();
            inputEl = await waitForPromptInput(8000, false);
        }

        if (!inputEl || !inputEl.isConnected) {
            throw new Error("Could not find active prompt textarea in current ChatGPT room.");
        }

        // บันทึก Baseline ของห้องปัจจุบัน ณ จุดที่จะส่งข้อความจริง
        const baselineResponse = getLatestAssistantResponse();
        const baselineTurns = getConversationTurnCount();
        const baselineAssistantTurns = getAssistantTurnContainers().length;
        const activeRoomPathBeforeTyping = window.location.pathname;

        updateStatus("Injecting prompt...", "#3b82f6");

        inputEl.scrollIntoView({ behavior: 'instant', block: 'center' });
        inputEl.click();
        inputEl.focus();

        if (!inputEl.isConnected) {
            inputEl = findPromptInput();
            if (!inputEl) throw new Error("Prompt input became detached during focus.");
            inputEl.focus();
        }

        if (inputEl.tagName.toLowerCase() === 'textarea') {
            inputEl.value = promptText;
            inputEl.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
            inputEl.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
        } else {
            if (inputEl.textContent && inputEl.textContent.trim().length > 0) {
                try {
                    document.execCommand('selectAll', false, null);
                    document.execCommand('delete', false, null);
                    await new Promise(r => setTimeout(r, 50));
                } catch (e) { }
            }

            let inputAccepted = false;
            try {
                const dt = new DataTransfer();
                dt.setData('text/plain', promptText);
                const pasteEvt = new ClipboardEvent('paste', {
                    bubbles: true,
                    cancelable: true,
                    composed: true,
                    clipboardData: dt
                });
                inputEl.dispatchEvent(pasteEvt);
                await new Promise(r => setTimeout(r, 120));

                inputEl = findPromptInput() || inputEl;
                if (inputEl.textContent && inputEl.textContent.trim().length > 0) {
                    inputAccepted = true;
                    console.log("[ATF Bridge] ✅ Synthetic paste accepted in active room! Length:", inputEl.textContent.length);
                }
            } catch (e) {
                console.warn("[ATF Bridge] Synthetic paste error:", e);
            }

            if (!inputAccepted || !inputEl.textContent || inputEl.textContent.trim().length === 0) {
                try {
                    inputEl = findPromptInput() || inputEl;
                    inputEl.focus();
                    inputAccepted = document.execCommand('insertText', false, promptText);
                } catch (e) {
                    inputAccepted = false;
                }
            }

            if (!inputAccepted || !inputEl.textContent || inputEl.textContent.trim().length === 0) {
                console.warn("[ATF Bridge] execCommand did not populate text. Applying robust Paragraph injection...");
                inputEl = findPromptInput() || inputEl;
                let p = inputEl.querySelector('p');
                if (!p) {
                    p = document.createElement('p');
                    inputEl.innerHTML = '';
                    inputEl.appendChild(p);
                }
                p.textContent = promptText;
            }

            inputEl.dispatchEvent(new InputEvent('input', {
                bubbles: true,
                cancelable: true,
                composed: true,
                inputType: 'insertText',
                data: promptText
            }));
            inputEl.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
            inputEl.dispatchEvent(new Event('change', { bubbles: true, composed: true }));

            const showInTextFieldBtns = Array.from(document.querySelectorAll('main button')).filter(b => {
                const t = (b.innerText || b.getAttribute('aria-label') || '').toLowerCase();
                return t.includes('show in text field') || t.includes('แสดงในช่องข้อความ');
            });
            for (const btn of showInTextFieldBtns) {
                try { btn.click(); } catch (e) { }
            }
        }

        const verifyInput = findPromptInput();
        if (!verifyInput || (verifyInput.value || verifyInput.textContent || "").trim().length === 0) {
            throw new Error("Prompt failed to populate into the visible chat input box.");
        }

        // ใช้เวลาจริง (Wall-Clock Time สูงสุด 2.5 วินาที) แทนการนับรอบ เพื่อป้องกัน Background Tab Throttling
        let sendBtn = null;
        const btnWaitStart = Date.now();
        while (Date.now() - btnWaitStart < 2500) {
            await new Promise(r => setTimeout(r, 100));
            sendBtn = getSendButton();
            if (sendBtn && sendBtn.isConnected && !sendBtn.disabled && sendBtn.getAttribute('aria-disabled') !== 'true') {
                break;
            }
        }

        if (sendBtn && sendBtn.isConnected && !sendBtn.disabled && sendBtn.getAttribute('aria-disabled') !== 'true') {
            console.log(`[ATF Bridge] 🚀 Clicking Send in active room (${activeRoomPathBeforeTyping} -> ${window.location.pathname}).`);
            sendBtn.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true }));
            sendBtn.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true }));
            sendBtn.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, cancelable: true }));
            sendBtn.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, cancelable: true }));
            sendBtn.click();
        } else {
            console.warn("[ATF Bridge] ⚡ Send button pending, attempting Enter key & form submit on active input...");
            const activeInputNow = findPromptInput() || inputEl;
            activeInputNow.focus();
            activeInputNow.dispatchEvent(new KeyboardEvent('keydown', {
                key: 'Enter',
                code: 'Enter',
                keyCode: 13,
                which: 13,
                bubbles: true,
                cancelable: true
            }));

            const form = activeInputNow.closest('form');
            if (form && typeof form.requestSubmit === 'function') {
                try { form.requestSubmit(); } catch (e) { }
            }
        }

        return {
            baselineResponse,
            baselineTurns,
            baselineAssistantTurns
        };
    }

    // --- 6. Main Polling and Task Execution Loop ---
    async function processTask(task) {
        if (isNavigating) return;
        isProcessing = true;
        currentTask = task;
        currentTaskId = task.task_id;
        currentTaskAction = task.action || "send_prompt";

        // จัดการ Action: probe_status
        if (task.action === "probe_status") {
            try {
                const limitInfo = checkAccountRateLimit();
                const inputEl = findPromptInput();
                const canSend = (inputEl !== null) && !limitInfo.isRateLimited;
                console.log(`[ATF Bridge] Probe check: can_send=${canSend}, is_rate_limited=${limitInfo.isRateLimited}`);
                await sendHttpRequest("POST", "/bridge/result", {
                    task_id: task.task_id,
                    status: "done",
                    action: "probe_status",
                    can_send: canSend,
                    is_rate_limited: limitInfo.isRateLimited,
                    reason: limitInfo.reason
                });
            } catch (err) {
                await sendHttpRequest("POST", "/bridge/result", {
                    task_id: task.task_id,
                    status: "error",
                    error: err.message
                });
            } finally {
                isProcessing = false;
                currentTask = null;
                currentTaskId = null;
                currentTaskAction = null;
            }
            return;
        }

        // จัดการ Action: refresh_page
        if (task.action === "refresh_page") {
            console.log("[ATF Bridge] Refreshing page as requested by Sentinel Watchdog...");
            updateStatus("Refreshing page for cooldown check...", "#f59e0b");
            isNavigating = true;
            await sendHttpRequest("POST", "/bridge/result", {
                task_id: task.task_id,
                status: "done",
                action: "refresh_page"
            });
            setTimeout(() => {
                window.location.reload();
            }, 400);
            return;
        }

        // จัดการ Action: new_chat
        if (task.action === "new_chat") {
            try {
                await triggerNewChat();

                await sendHttpRequest("POST", "/bridge/result", {
                    task_id: task.task_id,
                    content: "New chat initialized",
                    status: "done",
                    action: "new_chat"
                });
            } catch (err) {
                if (err && err.message === "NAVIGATION_IN_PROGRESS") {
                    return;
                }
                console.warn("[ATF Bridge] new_chat handling error:", err);
                await sendHttpRequest("POST", "/bridge/result", {
                    task_id: task.task_id,
                    content: "",
                    status: "error",
                    error: err.message
                });
            } finally {
                if (!isNavigating) {
                    isProcessing = false;
                    currentTask = null;
                    currentTaskId = null;
                    currentTaskAction = null;
                }
            }
            return;
        }

        // จัดการ Action: send_prompt
        await requestScreenWakeLock();
        updateStatus(`Running Task #${task.task_id.slice(0, 6)}...`, "#3b82f6");

        try {
            const {
                baselineResponse: initialResponse,
                baselineTurns: initialTurns
            } = await setPromptAndSend(task.prompt);

            updateStatus("Waiting for ChatGPT to start...", "#3b82f6");
            const sendWaitStart = Date.now();
            let retryCycle = 0;
            while (true) {
                await new Promise(r => setTimeout(r, 350));
                retryCycle++;
                const elapsedSendMs = Date.now() - sendWaitStart;

                const currentTurns = getConversationTurnCount();
                const latestText = getLatestAssistantResponse();
                const hasNewResponse = (latestText && latestText.trim().length > 0 && latestText !== initialResponse);

                const inputNow = findPromptInput();
                const hasText = inputNow && (inputNow.value || inputNow.textContent || "").trim().length > 0;

                // หากตรวจพบการตอบกลับ หรือจำนวน Turn เพิ่มขึ้น หรือข้อความถูกส่งออกจากกล่องพิมพ์เรียบร้อยแล้ว ให้เข้าสู่โหมดรอรับคำตอบทันที
                if (isGenerating() || currentTurns > initialTurns || hasNewResponse || (!hasText && elapsedSendMs >= 1500)) {
                    console.log(`[ATF Bridge] Transitioning to response monitor (Turns: ${initialTurns} -> ${currentTurns}, Generating: ${isGenerating()}, InputCleared: ${!hasText})`);
                    break;
                }

                if (checkChatLimitWarning()) {
                    throw new Error("ChatGPT Message Limit Reached (Banner detected).");
                }

                const alertEl = document.querySelector('main [role="alert"], [role="dialog"] [role="alert"], main div[class*="error"], main div[class*="danger"]');
                if (alertEl && alertEl.isConnected) {
                    const alertText = alertEl.innerText ? alertEl.innerText.trim() : "";
                    if (alertText.length > 0 && !alertText.toLowerCase().includes("tip")) {
                        throw new Error(`ChatGPT Web Error: ${alertText}`);
                    }
                }

                // หากข้อความยังคงค้างอยู่ในกล่องพิมพ์ ให้กดปุ่ม Send ซ้ำ
                if (hasText && retryCycle % 2 === 0) {
                    console.log("[ATF Bridge] Text still in composer, re-triggering Send button...");
                    const retryBtn = getSendButton();
                    if (retryBtn && retryBtn.isConnected) {
                        retryBtn.removeAttribute('disabled');
                        retryBtn.setAttribute('aria-disabled', 'false');
                        retryBtn.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true }));
                        retryBtn.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true }));
                        retryBtn.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, cancelable: true }));
                        retryBtn.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, cancelable: true }));
                        retryBtn.click();
                    }
                }

                // หากพยายามกดส่งเกิน 10 วินาที (Wall-Clock) แล้วข้อความยังค้างในกล่อง
                if (elapsedSendMs >= 10000 && hasText) {
                    const limitStatus = checkAccountRateLimit();
                    console.warn("[ATF Bridge] Send button is blocked / unresponsive! limitStatus:", limitStatus);
                    if (inputNow) clearPromptInput(inputNow);
                    throw new Error(limitStatus.isRateLimited ? `ChatGPT Rate Limit Active: ${limitStatus.reason}` : "ChatGPT Send Button Blocked or Unresponsive.");
                }
            }

            updateStatus("Generating response...", "#8b5cf6");

            let lastText = "";
            let stableCount = 0;
            let stableValidJsonCount = 0;
            let thinkingStartMs = Date.now();
            let postStopIdleStartMs = null;

            while (true) {
                await new Promise(r => setTimeout(r, 900));
                const currentText = getLatestAssistantResponse();
                const generating = isGenerating();
                const hasFreshText = Boolean(currentText && currentText.length > 20 && currentText !== initialResponse);

                // ตรวจสอบ Error Alert ของ ChatGPT
                const alertEl = document.querySelector('main [role="alert"], main div[class*="error"], main div[class*="danger"]');
                if (alertEl && alertEl.isConnected && !generating && !hasFreshText) {
                    const alertText = alertEl.innerText ? alertEl.innerText.trim() : "";
                    if (alertText.length > 0 && !alertText.toLowerCase().includes("tip")) {
                        throw new Error(`ChatGPT Web Error: ${alertText}`);
                    }
                }

                // อัปเดตสถานะบน Widget ทุกกรณี (ป้องกันอาการค้างที่ "ChatGPT Thinking / Generating..." หลังตอบจบ!)
                if (hasFreshText) {
                    postStopIdleStartMs = null;
                    updateStatus(`Receiving response (${currentText.length} chars)...`, "#8b5cf6");
                } else if (generating) {
                    postStopIdleStartMs = null;
                    const thinkSec = Math.round((Date.now() - thinkingStartMs) / 1000);
                    updateStatus(`ChatGPT Thinking / Generating (${thinkSec}s)...`, "#8b5cf6");
                    if (thinkSec >= 240) {
                        throw new Error("ChatGPT Thinking timed out after 240s.");
                    }
                } else {
                    if (!postStopIdleStartMs) postStopIdleStartMs = Date.now();
                    const idleSec = Math.round((Date.now() - postStopIdleStartMs) / 1000);
                    updateStatus(`Waiting for response text (${idleSec}s/90s)...`, "#f59e0b");
                    if (idleSec >= 90) {
                        throw new Error("ChatGPT stopped generating without readable response text (90s timeout).");
                    }
                }

                // กรณีที่สกัด JSON Object หรือ JSON Array ที่สมบูรณ์และ Parse ผ่านแล้ว และข้อความนิ่งสนิท
                if (hasFreshText && currentText === lastText && isCompleteValidJson(currentText)) {
                    stableValidJsonCount++;
                    if ((!generating && stableValidJsonCount >= 1) || stableValidJsonCount >= 3) {
                        console.log("[ATF Bridge] ✅ Complete & Valid JSON Confirmed! Length:", currentText.length);
                        break;
                    }
                } else {
                    stableValidJsonCount = 0;
                }

                if (generating) {
                    stableCount = 0;
                    lastText = currentText;
                    continue;
                }

                if (currentText.length > lastText.length) {
                    lastText = currentText;
                    stableCount = 0;
                    continue;
                }

                if (hasFreshText && currentText === lastText) {
                    stableCount++;
                    const trimmed = currentText.trim();
                    const isJsonArray = trimmed.startsWith("[") || trimmed.includes("```json\n[") || trimmed.includes("```\n[");
                    const isJsonObj = trimmed.startsWith("{") || trimmed.includes("```json\n{") || trimmed.includes("```\n{");
                    const isJsonComplete =
                        (isJsonArray && (trimmed.endsWith("]") || trimmed.endsWith("```"))) ||
                        (isJsonObj && (trimmed.endsWith("}") || trimmed.endsWith("```")));

                    if ((isJsonComplete && stableCount >= 1) || stableCount >= 3) {
                        console.log("[ATF Bridge] State-Based Completion Confirmed! Response size:", currentText.length);
                        break;
                    }
                } else if (hasFreshText) {
                    lastText = currentText;
                    stableCount = 0;
                }
            }

            const finalResponse = getLatestAssistantResponse() || lastText;
            const limitDetected = checkChatLimitWarning();

            if (!finalResponse || finalResponse.trim().length === 0 || finalResponse === initialResponse) {
                const alertEl = document.querySelector('main [role="alert"], main div[class*="error"], main div[class*="danger"], main div[class*="warning"]');
                const rawAlert = alertEl ? (alertEl.innerText || "").trim() : "";
                const errMsg = rawAlert.length > 0 ? rawAlert : "ChatGPT returned an empty or unchanged response.";
                throw new Error(errMsg);
            }

            updateStatus("Submitting result...", "#10b981");

            await sendHttpRequest("POST", "/bridge/result", {
                task_id: task.task_id,
                content: finalResponse,
                status: "done",
                chat_limit_reached: limitDetected
            });

            updateStatus(limitDetected ? "Limit Detected! Need New Chat" : "Ready (Task Completed)", limitDetected ? "#f59e0b" : "#22c55e");
        } catch (err) {
            if (err && err.message === "NAVIGATION_IN_PROGRESS") {
                return;
            }
            console.error("[ATF Bridge Error]:", err);

            try {
                const lingeringInput = findPromptInput();
                if (lingeringInput) {
                    clearPromptInput(lingeringInput);
                }
            } catch (recErr) { }

            const safeErrMsg = (err && err.message && err.message.trim().length > 0) ? err.message.trim() : "Unknown ChatGPT Bridge Error";
            const limitCheck = checkAccountRateLimit();
            const isAccountRateLimit = limitCheck.isRateLimited ||
                ["try again after", "too many requests", "rate limit", "usage cap", "usage limit", "คุณถึงขีดจำกัดแล้ว", "send button blocked", "blocked", "silent usage limit active"].some(kw => safeErrMsg.toLowerCase().includes(kw));

            updateStatus(isAccountRateLimit ? "Rate Limited! Sentinel Paused" : `Error: ${safeErrMsg.slice(0, 30)}`, "#ef4444");
            try {
                await sendHttpRequest("POST", "/bridge/result", {
                    task_id: task.task_id,
                    content: "",
                    status: isAccountRateLimit ? "rate_limited" : "error",
                    is_rate_limited: isAccountRateLimit,
                    wait_minutes: limitCheck.waitMinutes || null,
                    chat_limit_reached: hasContextLimitBanner() !== null,
                    error: limitCheck.waitMinutes && !safeErrMsg.includes(limitCheck.reason) ? `${safeErrMsg} | ${limitCheck.reason}` : safeErrMsg
                });
            } catch (postErr) {
                console.error("[ATF Bridge Error Report Failed]:", postErr);
            }
        } finally {
            if (!isNavigating) {
                isProcessing = false;
                currentTask = null;
                currentTaskId = null;
                currentTaskAction = null;
            }
        }
    }

    // --- 7. Hard Navigation Recovery Handshake (รองรับทั้ง new_chat และ send_prompt ที่สั่งรีโหลดหน้าใหม่) ---
    async function handlePendingHardNavigation() {
        const pendingTaskJson = sessionStorage.getItem("atf_pending_task");
        const legacyPendingNewChatId = sessionStorage.getItem("atf_pending_new_chat");

        sessionStorage.removeItem("atf_pending_task");
        sessionStorage.removeItem("atf_pending_new_chat");

        let restoredTask = null;
        if (pendingTaskJson) {
            try {
                restoredTask = JSON.parse(pendingTaskJson);
            } catch (e) { }
        } else if (legacyPendingNewChatId) {
            restoredTask = { task_id: legacyPendingNewChatId, action: "new_chat" };
        }

        if (!restoredTask || !restoredTask.task_id) return;

        console.log("[ATF Bridge] 🔄 Completing Hard Navigation handshake for Task:", restoredTask.task_id, "Action:", restoredTask.action);
        updateStatus("Initializing Fresh Chat...", "#f59e0b");

        const freshInput = await waitForPromptInput(12000, false);
        if (freshInput) {
            clearAttachmentChips();
            clearPromptInput(freshInput);
            updateStatus("New Chat Ready", "#22c55e");
        }

        if ((!restoredTask.action || restoredTask.action === "send_prompt") && restoredTask.prompt) {  // งานส่ง prompt จาก server ไม่มีช่อง action
            console.log("[ATF Bridge] 🚀 Resuming pending send_prompt task immediately in fresh New Chat!");
            await processTask(restoredTask);
            return;
        }

        try {
            await sendHttpRequest("POST", "/bridge/result", {
                task_id: restoredTask.task_id,
                content: "New chat initialized after hard navigation",
                status: "done",
                action: "new_chat"
            });
            console.log("[ATF Bridge] ✅ Hard Navigation New Chat confirmed to Bridge Server.");
        } catch (e) {
            console.warn("[ATF Bridge] Failed to report hard navigation new_chat result:", e);
        }
    }

    async function pollLoop() {
        if (!isProcessing && !isPaused && !isNavigating) {
            try {
                const res = await sendHttpRequest("GET", "/bridge/poll");
                if (res && res.has_task && res.task) {
                    await processTask(res.task);
                } else {
                    updateStatus("Connected & Idle", "#22c55e");
                }
            } catch (err) {
                updateStatus("Bridge Server Offline", "#ef4444");
            }
        }
        setTimeout(pollLoop, POLL_INTERVAL_MS);
    }

    console.log("[ATF] ChatGPT Web Bridge Userscript v3.1 initialized.");
    (async () => {
        await handlePendingHardNavigation();
        setTimeout(pollLoop, 1000);
    })();
})();
