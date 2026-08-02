// dongfeng1-adapter-proxy-v3.js — 讯飞一号 Anthropic 直通 + 抢占式高频重连
// 主人比喻: "水管断了就猛怼回总管,谁试得多谁挤进去"
// Claude Code(WSL) → 本适配器(15722) → 讯飞一号 maas-coding-api.cn-huabei-1.xf-yun.com/anthropic
const http = require('http');
const https = require('https');
const fs = require('fs');
const path = require('path');
// 共享 keep-alive agent — 连接复用,避免高并发时狂打新TCP+TLS握手触发讯飞新建连接限流
const KEEPALIVE_AGENT = new https.Agent({ keepAlive: true, maxSockets: 32, maxFreeSockets: 8, timeout: 60000 });

function loadConfig() {
  const cfgPath = path.join(__dirname, 'dongfeng-config.json');
  try { return JSON.parse(fs.readFileSync(cfgPath, 'utf-8')); }
  catch (e) { console.log('[CONFIG] 无法读 ' + cfgPath + ': ' + e.message); return {}; }
}
let CONFIG = loadConfig();
function gc(key, envVar, def) {
  if (CONFIG && CONFIG[key] !== undefined) return CONFIG[key];
  if (process.env[envVar] !== undefined) return typeof def === 'number' ? parseInt(process.env[envVar]) : process.env[envVar];
  return def;
}
function refreshConfig() {
  CONFIG = loadConfig();
  UPSTREAM_BASE_URL = gc('base_url', 'UPSTREAM_BASE_URL', 'https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic');
  UPSTREAM_API_KEY = gc('api_key', 'UPSTREAM_API_KEY', '');
  PRIMARY_MODEL = gc('primary_model', 'PRIMARY_MODEL', 'xopglm52');
}
let UPSTREAM_BASE_URL = gc('base_url', 'UPSTREAM_BASE_URL', 'https://maas-coding-api.cn-huabei-1.xf-yun.com/anthropic');
let UPSTREAM_API_KEY = gc('api_key', 'UPSTREAM_API_KEY', '');
let PRIMARY_MODEL = gc('primary_model', 'PRIMARY_MODEL', 'xopglm52');
const FALLBACK_MODEL = gc('fallback_model', 'FALLBACK_MODEL', 'xopdeepseekv4pro');
const LISTEN_PORT = parseInt(gc('listen_port', 'LISTEN_PORT', 15722));
const GRAB_RETRY_COUNT = parseInt(gc('grab_retry_count', 'GRAB_RETRY_COUNT', 60));
const GRAB_RETRY_MS = parseInt(gc('grab_retry_ms', 'GRAB_RETRY_MS', 300));
const STREAM_IDLE_TIMEOUT_MS = parseInt(gc('stream_idle_timeout_ms', 'STREAM_IDLE_TIMEOUT_MS', 45000));
const CONNECT_TIMEOUT_MS = parseInt(gc('connect_timeout_ms', 'CONNECT_TIMEOUT_MS', 15000));
const FIRST_BYTE_TIMEOUT_MS = parseInt(gc('first_byte_timeout_ms', 'FIRST_BYTE_TIMEOUT_MS', 15000));
const MAX_STREAM_RESEND = parseInt(gc('max_stream_resend', 'MAX_STREAM_RESEND', 3));
const REQUEST_TOTAL_TIMEOUT_MS = parseInt(gc('request_total_timeout_ms', 'REQUEST_TOTAL_TIMEOUT_MS', 60000)); // 单请求总超时60s,防卡死v3

const MODEL_MAP = gc('model_map', 'MODEL_MAP', {
  'glm-5.2':'xopglm52','glm-5.1':'xopglm51','glm-5':'xopglm5',
  'deepseek-v4-pro':'xopdeepseekv4pro','deepseek-v4-flash':'xopdeepseekv4flash','deepseek-v3.2':'xopdeepseekv32',
  'kimi-k2.6':'xopkimik26','kimi-k2.5':'xopkimik25',
  'qwen3.5-397b':'xopqwen35397b','qwen3.6-v3.5b':'xopqwen36v35b','qwen3.5-v3.5b':'xopqwen35v35b',
  'minimax-m2.5':'xminimaxm25','glm-v4.7-flash':'xopglmv47flash',
  'claude-sonnet-4-6':'xopglm52','claude-sonnet-4-5':'xopglm52','claude-sonnet-5':'xopglm52',
  'claude-opus-4-8':'xopglm52','claude-opus-4':'xopglm52',
  'claude-haiku-4-5':'xopglm51','claude-haiku-4':'xopglm51','claude-fable-5':'xopglm52',
});

const LOG_FILE = gc('log_file', 'LOG_FILE', path.join(__dirname, 'dongfeng1-adapter-v3.log'));
function log(tag, msg) {
  const ts = new Date().toISOString();
  const line = '[' + ts + '] [' + tag + '] ' + (typeof msg === 'object' ? JSON.stringify(msg) : msg);
  console.log(line);
  try { fs.appendFileSync(LOG_FILE, line + '\n'); } catch (e) {}
}
const STATS = { total_requests:0, success_requests:0, failed_requests:0, fallback_used:0, stream_reconnects:0, grab_retries_total:0, last_error:null, last_success:null, model_stats:{} };
function bumpModel(m, ok) { if(!STATS.model_stats[m]) STATS.model_stats[m]={success:0,fail:0}; if(ok) STATS.model_stats[m].success++; else STATS.model_stats[m].fail++; }

// 判定: 强制断线/可抢占重试 (主人规则: 503 system busy = 强制断线, 必须抢)
function isForceDisconnect(err) {
  if (!err) return false;
  const sc = err.statusCode;
  const body = ((err.body||'') + ' ' + (err.message||'')).toLowerCase();
  if (sc === 401) return false;
  if (sc === 403 && /无权访问|无权限|forbidden|not authorized|invalid.*key/.test(body)) return false;
  if (sc === 400 && !/overloaded|rate.?limit|too many|busy|temporarily|queue/.test(body)) return false;
  // 503 system busy / 5xx / 429 / 断流 / 超时 / 未知 — 全部抢占
  return true;
}

// 尊重 retry-after 头 — 讯飞明确要求等待时不再硬刚,但设安全上限避免浪费抢占窗口
// 逻辑: 读 retry-after-ms(毫秒) 或 retry-after(秒),取 min(讯飞要求, GRAB_RETRY_MS)
//   - 讯飞没给头 -> 用默认 GRAB_RETRY_MS (保持原硬刚行为)
//   - 讯飞给的比 GRAB_RETRY_MS 短 -> 照讯飞的 (省握手)
//   - 讯飞给的比 GRAB_RETRY_MS 长 -> 仍用 GRAB_RETRY_MS (抢占窗口宝贵,不盲目顺从)
function getRetryDelayMs(err, defaultMs) {
  try {
    const h = err && err.responseHeaders;
    if (!h) return defaultMs;
    // retry-after-ms (毫秒, 优先)
    const rams = h['retry-after-ms'] || h['Retry-After-Ms'] || h['retry-after-ms'] || h['RETRY-AFTER-MS'];
    if (rams) {
      const v = parseFloat(rams);
      if (!isNaN(v) && v >= 0 && v <= defaultMs) return v;
    }
    // retry-after (秒, 或 HTTP date)
    const ra = h['retry-after'] || h['Retry-After'] || h['retry-after'] || h['RETRY-AFTER'];
    if (ra) {
      const sec = parseFloat(ra);
      if (!isNaN(sec)) {
        const vMs = sec * 1000;
        if (vMs >= 0 && vMs <= defaultMs) return vMs;
        // HTTP date 格式: 不解析,用默认 (date 通常表示很长的等待,抢占不该顺从)
      }
    }
  } catch (e) {}
  return defaultMs;
}

function makeUpstreamRequest(anthroReq, mappedModel, attemptNum) {
  const bodyStr = JSON.stringify({ ...anthroReq, model: mappedModel });
  // 讯飞端点必须是完整 /anthropic/v1/messages — 不能用 new URL('/v1/messages', base) 因为绝对路径会覆盖 /anthropic
  const fullUrlStr = UPSTREAM_BASE_URL.replace(/\/$/, '') + '/v1/messages';
  const url = new URL(fullUrlStr);
  const httpModule = url.protocol === 'https:' ? https : http;
  const options = {
    hostname: url.hostname, port: url.port || (url.protocol === 'https:' ? 443 : 80),
    path: url.pathname, method: 'POST',
    headers: { 'Content-Type':'application/json', 'Content-Length':Buffer.byteLength(bodyStr),
               'x-api-key': UPSTREAM_API_KEY, 'anthropic-version':'2023-06-01',
               'Connection': 'keep-alive' },
    timeout: CONNECT_TIMEOUT_MS,
    agent: KEEPALIVE_AGENT,  // 连接复用: 高并发下不再狂打新握手,避免讯飞新建连接限流
  };
  return new Promise((resolve, reject) => {
    const req = httpModule.request(options, (res) => {
      // 首字节超时: 用定时器, 不监听data(监听data会让流进入flowing模式消费掉body,导致下游pipe收到空)
      let settled = false;
      const fbTimer = setTimeout(() => {
        if (!settled) { settled = true; log('FIRSTBYTE_TIMEOUT', 'model=' + mappedModel + ' attempt=' + attemptNum); try{res.destroy();}catch(e){} reject(new Error('first_byte_timeout')); }
      }, FIRST_BYTE_TIMEOUT_MS);
      // 成功(2xx): 立即resolve, 流保持paused模式, 下游pipe能读完整body
      if (res.statusCode >= 200 && res.statusCode < 300) {
        settled = true; clearTimeout(fbTimer);
        resolve({ res, model: mappedModel });
      } else {
        // 错误: 读body判断错误类型
        let chunks = [];
        res.on('data', c => chunks.push(c));
        res.on('end', () => {
          if (settled) return; settled = true; clearTimeout(fbTimer);
          const errBody = Buffer.concat(chunks).toString('utf-8').substring(0, 300);
          const e = new Error('HTTP ' + res.statusCode + ': ' + errBody);
          e.statusCode = res.statusCode; e.body = errBody; e.responseHeaders = res.headers;
          reject(e);
        });
      }
    });
    req.on('error', (e) => { log('TCP_ERR', 'model=' + mappedModel + ' attempt=' + attemptNum + ' ' + (e.code||'') + ' ' + e.message); reject(e); });
    req.on('timeout', () => { log('CONN_TIMEOUT', 'model=' + mappedModel + ' attempt=' + attemptNum); req.destroy(new Error('connect_timeout')); });
    req.write(bodyStr); req.end();
  });
}

async function requestWithGrabRetry(anthroReq, isStream) {
  // 只死磕primary模型(xopglm52),不切fallback — 主人要求WSL CC必须用xopglm52
  // 平台忙时所有模型都连不上,换fallback没用,且fallback是不同模型(5.1)会给出错误回答
  const models = [PRIMARY_MODEL];
  let lastError = null;
  const startTime = Date.now(); // 单请求总超时起点
  for (let mi = 0; mi < models.length; mi++) {
    const m = models[mi];
    if (mi > 0) STATS.fallback_used++;
    for (let retry = 0; retry < GRAB_RETRY_COUNT; retry++) {
      // 防卡死: 单请求超过REQUEST_TOTAL_TIMEOUT_MS就放弃,不阻塞其他请求
      if (Date.now() - startTime > REQUEST_TOTAL_TIMEOUT_MS) {
        log('REQ_TIMEOUT', '单请求超过' + REQUEST_TOTAL_TIMEOUT_MS + 'ms, 放弃防止卡死v3 (attempt=' + (retry+1) + ')');
        STATS.failed_requests++; STATS.last_error = 'request_total_timeout ' + REQUEST_TOTAL_TIMEOUT_MS + 'ms';
        throw new Error('request_total_timeout: single request exceeded ' + REQUEST_TOTAL_TIMEOUT_MS + 'ms');
      }
      try {
        STATS.grab_retries_total++;
        if (retry === 0 || retry % 10 === 9) log('GRAB', 'model=' + m + ' attempt=' + (retry+1) + '/' + GRAB_RETRY_COUNT + ' stream=' + isStream);
        const { res } = await makeUpstreamRequest(anthroReq, m, retry+1);
        STATS.success_requests++; STATS.last_success = new Date().toISOString(); bumpModel(m, true);
        log('OK', 'model=' + m + ' attempt=' + (retry+1) + ' status=' + res.statusCode);
        return { res, model: m };
      } catch (e) {
        lastError = e; bumpModel(m, false);
        if (!isForceDisconnect(e)) { log('GIVEUP', 'model=' + m + ' 不可重试 ' + (e.statusCode||'') + ' ' + (e.message||'').substring(0,80)); break; }
        if (retry < GRAB_RETRY_COUNT - 1) { const _delay = getRetryDelayMs(e, GRAB_RETRY_MS); if (_delay !== GRAB_RETRY_MS) log('RETRY_AFTER', 'model=' + m + ' retry-after=' + _delay + 'ms (override ' + GRAB_RETRY_MS + ')'); await new Promise(r => setTimeout(r, _delay)); }
      }
    }
  }
  STATS.failed_requests++; STATS.last_error = (lastError && (lastError.statusCode + ' ' + lastError.message)) || 'unknown';
  log('ALL_FAIL', STATS.last_error);
  throw lastError || new Error('all models failed');
}

function attachStreamWatchdog(res, onIdle) {
  let lastData = Date.now();
  let stopped = false;
  const timer = setInterval(() => {
    if (stopped) return;
    if (Date.now() - lastData > STREAM_IDLE_TIMEOUT_MS) {
      stopped = true; clearInterval(timer);
      log('STREAM_IDLE', STREAM_IDLE_TIMEOUT_MS + 'ms 无数据, 水管断开');
      // Graceful: send Anthropic error SSE so downstream (ccswitch) can flush converter
      try {
        if (!res.writableEnded) {
          res.write('event: error\ndata: ' + JSON.stringify({type:'error', error:{type:'overloaded_error', message:'upstream stream idle timeout'}}) + '\n\n');
          res.end();
        }
      } catch(e){}
      onIdle();
    }
  }, 5000);
  res.on('data', () => { lastData = Date.now(); });
  res.on('end', () => { stopped = true; clearInterval(timer); });
  res.on('error', () => { stopped = true; clearInterval(timer); });
  return function() { stopped = true; clearInterval(timer); };
}

function resJson(res, code, obj, raw) {
  const body = raw ? obj : JSON.stringify(obj);
  res.writeHead(code, { 'Content-Type': 'application/json' });
  res.end(body);
}

const server = http.createServer(async (req, res) => {
  if (req.method === 'GET' && req.url === '/health') {
    resJson(res, 200, { ok:true, service:'dongfeng1-adapter-v3', base_url:UPSTREAM_BASE_URL, primary_model:PRIMARY_MODEL, fallback_model:FALLBACK_MODEL, listen_port:LISTEN_PORT, model_map:MODEL_MAP, stats:STATS, grab_config:{count:GRAB_RETRY_COUNT, ms:GRAB_RETRY_MS, stream_idle_ms:STREAM_IDLE_TIMEOUT_MS} });
    return;
  }
  if (req.method === 'GET' && req.url === '/stats') { resJson(res, 200, STATS); return; }
  if (req.method === 'GET' && req.url === '/reload') { refreshConfig(); log('RELOAD', 'primary=' + PRIMARY_MODEL + ' base=' + UPSTREAM_BASE_URL); resJson(res, 200, { ok:true, primary:PRIMARY_MODEL, base:UPSTREAM_BASE_URL }); return; }
  if (req.method !== 'POST' || !req.url.startsWith('/v1/messages')) { resJson(res, 404, { type:'error', error:{ type:'invalid_request_error', message:'use POST /v1/messages' }}); return; }

  let chunks = [];
  for await (const c of req) chunks.push(c);
  const bodyStr = Buffer.concat(chunks).toString('utf-8');
  let anthroReq;
  try { anthroReq = JSON.parse(bodyStr); } catch (e) { resJson(res, 400, { type:'error', error:{ type:'invalid_request_error', message:'invalid JSON' }}); return; }

  const isStream = anthroReq.stream === true;
  STATS.total_requests++;
  log('REQ', 'client_model=' + anthroReq.model + ' stream=' + isStream);

  if (isStream) {
    for (let attempt = 0; attempt < MAX_STREAM_RESEND; attempt++) {
      try {
        const upstream = (await requestWithGrabRetry(anthroReq, true)).res;
        res.writeHead(200, {
          'Content-Type': upstream.headers['content-type'] || 'text/event-stream',
          'Cache-Control': 'no-cache', 'Connection': 'keep-alive',
        });
        const stopWatch = attachStreamWatchdog(upstream, () => {
          STATS.stream_reconnects++;
          log('STREAM_RESEND', '流中断 attempt=' + (attempt+1) + '/' + MAX_STREAM_RESEND);
          // Don't res.end() here - attachStreamWatchdog already did graceful end
        });
        upstream.pipe(res);
        upstream.on('end', () => { stopWatch(); });
        upstream.on('error', (e) => {
          stopWatch();
          log('STREAM_UPSTREAM_ERR', 'upstream error: ' + (e && e.message || e));
          // Send Anthropic error SSE so ccswitch converter can flush properly
          try {
            if (!res.writableEnded) {
              res.write('event: error\ndata: ' + JSON.stringify({type:'error', error:{type:'api_error', message:'upstream stream error: ' + (e && e.message || 'unknown')}}) + '\n\n');
              res.end();
            }
          } catch(err){}
        });
        return;
      } catch (e) {
        log('STREAM_FAIL', 'attempt=' + (attempt+1) + '/' + MAX_STREAM_RESEND + ' ' + (e && e.message));
        if (attempt < MAX_STREAM_RESEND - 1) { STATS.stream_reconnects++; continue; }
        resJson(res, 502, { type:'error', error:{ type:'upstream_error', message:String(e && e.message || e).substring(0,300) }});
        return;
      }
    }
    return;
  }

  // 非流式: 直接透传上游响应(状态码+头+body),不手动读body避免chunked丢数据
  try {
    const upstream = (await requestWithGrabRetry(anthroReq, false)).res;
    const upStatus = upstream.statusCode || 200;
    // 透传上游的content-type,去掉transfer-encoding(由Node按body自动处理)
    const upHeaders = { ...upstream.headers };
    delete upHeaders['transfer-encoding'];
    delete upHeaders['content-length'];  // 让Node根据实际body重算
    upHeaders['content-type'] = upHeaders['content-type'] || 'application/json';
    log('NONSTREAM_PIPE', 'status=' + upStatus + ' 透传上游响应');
    res.writeHead(upStatus, upHeaders);
    upstream.pipe(res);
    upstream.on('error', () => { try{res.end();}catch(e){} });
  } catch (e) {
    resJson(res, 502, { type:'error', error:{ type:'upstream_error', message:String(e && e.message || e).substring(0,300) }});
  }
});

server.listen(LISTEN_PORT, '0.0.0.0', () => {
  log('START', 'dongfeng1-adapter-v3 监听 127.0.0.1:' + LISTEN_PORT);
  log('START', '补丁: 尊重 retry-after 头 (取 min(讯飞要求, ' + GRAB_RETRY_MS + 'ms), 无头则硬刚 ' + GRAB_RETRY_MS + 'ms)');
  log('START', 'base=' + UPSTREAM_BASE_URL + ' primary=' + PRIMARY_MODEL + ' fallback=' + FALLBACK_MODEL);
  log('START', '抢占: ' + GRAB_RETRY_COUNT + '次×' + GRAB_RETRY_MS + 'ms=' + (GRAB_RETRY_COUNT*GRAB_RETRY_MS/1000).toFixed(1) + '秒窗口; 断流' + STREAM_IDLE_TIMEOUT_MS + 'ms; 重发' + MAX_STREAM_RESEND + '次');
  log('START', '日志: ' + LOG_FILE);
});
