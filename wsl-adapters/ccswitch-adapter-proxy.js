const https = require('https');
const http = require('http');
const fs = require('fs');
const path = require('path');

// ─── Upstream Configuration ──────────────────────────────────────────────
// 后端指向 v3 看门狗 (dongfeng1-adapter-proxy-v3.js, 15722) — 享受 1秒抢占重连
// 链路: Codex → cc-switch(15721, Responses→Messages转换) → v3看门狗(15722, 抢占重连) → 讯飞
const UPSTREAM_HOST = process.env.UPSTREAM_HOST || '127.0.0.1';
const UPSTREAM_PORT = parseInt(process.env.UPSTREAM_PORT || '15722');
const UPSTREAM_PATH_PREFIX = process.env.UPSTREAM_PATH_PREFIX || '';  // v3 端点直接是 /v1/messages, 不要 /anthropic 前缀
const UPSTREAM_API_KEY = process.env.UPSTREAM_API_KEY || 'UPSTREAM_API_KEY_ENV';
const UPSTREAM_MODEL = process.env.UPSTREAM_MODEL || 'xopglm52';  // 对齐 v3 主模型 xopglm52 (Codex config 用 xopglm51, 但 cc-switch 会把 glm-5.2/xopglm51 都映射到看门狗的 primary)
const LISTEN_PORT = parseInt(process.env.LISTEN_PORT || '15721');
const USE_HTTPS = false;  // 本地连接用 http

// 日志 (铁律: 新程序必须加日志)
const LOG_FILE = process.env.CCSWITCH_LOG || path.join(__dirname, 'ccswitch-adapter.log');
function log(msg) {
  const ts = new Date().toISOString();
  const line = '[' + ts + '] ' + (typeof msg === 'object' ? JSON.stringify(msg) : msg);
  console.log(line);
  try { fs.appendFileSync(LOG_FILE, line + '\n'); } catch (e) {}
}

// Helper: generate a random-ish ID
function genId(prefix) {
  return prefix + Math.random().toString(36).slice(2, 10);
}

// Helper: write an SSE event to the response
function writeSSE(res, event, data) {
  if (res.writableEnded) return;
  res.write('event: ' + event + '\ndata: ' + JSON.stringify(data) + '\n\n');
}

// Convert OpenAI Responses API request body to Anthropic Messages API request body
function convertRequestToAnthropic(respReq) {
  const messagesReq = {
    model: respReq.model,
    max_tokens: respReq.max_output_tokens || 4096,
    stream: respReq.stream || false,
    messages: []
  };

  // Convert input to messages
  if (typeof respReq.input === 'string') {
    messagesReq.messages.push({ role: 'user', content: respReq.input });
  } else if (Array.isArray(respReq.input)) {
    for (const item of respReq.input) {
      if (item.type === 'message' && item.role === 'user') {
        const content = convertInputContent(item.content);
        messagesReq.messages.push({ role: 'user', content });
      } else if (item.type === 'message' && item.role === 'assistant') {
        const content = convertOutputContent(item.content);
        messagesReq.messages.push({ role: 'assistant', content });
      } else if (item.type === 'function_call_output') {
        // Tool result from a previous turn — add as assistant message with tool_result
        // In Anthropic format, tool_result goes in a user message
        messagesReq.messages.push({
          role: 'user',
          content: [{
            type: 'tool_result',
            tool_use_id: item.call_id,
            content: item.output
          }]
        });
      }
    }
  }

  // Handle instructions as system message
  if (respReq.instructions) {
    messagesReq.system = respReq.instructions;
  }

  // Handle tools
  if (respReq.tools && respReq.tools.length > 0) {
    // 兼容两种格式: 新Responses平铺({type:"function",name,params}) + 旧OpenAI嵌套({type:"function",function:{name,...}})
    // 跳过非function内置tool(web_search/code_interpreter等讯飞不支持),否则undefined name导致400
    messagesReq.tools = respReq.tools
      .filter(tool => tool.type === 'function')
      .map(tool => {
        const fn = tool.function || tool;  // 嵌套取.function, 平铺用自身
        return {
          name: fn.name,
          description: fn.description || '',
          input_schema: fn.parameters || { type: 'object', properties: {} }
        };
      })
      .filter(t => t.name);  // 兜底:丢掉没name的
    if (messagesReq.tools.length === 0) delete messagesReq.tools;
  }

  return messagesReq;
}

function convertInputContent(content) {
  if (typeof content === 'string') return content;
  if (!Array.isArray(content)) return content;
  // Convert OpenAI input content parts to Anthropic format
  const parts = [];
  for (const c of content) {
    if (c.type === 'input_text') {
      parts.push({ type: 'text', text: c.text });
    } else if (c.type === 'input_image' && c.image_url) {
      // Extract base64 data or URL
      const url = c.image_url;
      if (url.startsWith('data:')) {
        const match = url.match(/^data:([^;]+);base64,(.+)$/);
        if (match) {
          parts.push({
            type: 'image',
            source: { type: 'base64', media_type: match[1], data: match[2] }
          });
        }
      } else {
        parts.push({
          type: 'image',
          source: { type: 'url', url }
        });
      }
    } else {
      // Pass through as-is
      parts.push(c);
    }
  }
  return parts.length === 1 && parts[0].type === 'text' ? parts[0].text : parts;
}

function convertOutputContent(content) {
  if (typeof content === 'string') return content;
  if (!Array.isArray(content)) return content;
  const parts = [];
  for (const c of content) {
    if (c.type === 'output_text') {
      parts.push({ type: 'text', text: c.text });
    } else if (c.type === 'function_call') {
      parts.push({
        type: 'tool_use',
        id: c.call_id || genId('toolu_'),
        name: c.name,
        input: typeof c.arguments === 'string' ? JSON.parse(c.arguments) : (c.arguments || {})
      });
    } else {
      parts.push(c);
    }
  }
  return parts.length === 1 && parts[0].type === 'text' ? parts[0].text : parts;
}

// Convert Anthropic non-streaming response to OpenAI Responses format
function convertAnthropicToOpenAI(anthroResp, model) {
  const openaiResp = {
    id: anthroResp.id || genId('resp-'),
    object: 'response',
    model: anthroResp.model || model || 'unknown',
    created_at: Math.floor(Date.now() / 1000),
    status: (anthroResp.stop_reason === 'end_turn' || anthroResp.stop_reason === 'stop') ? 'completed' : 'incomplete',
    output: [],
    usage: {
      input_tokens: anthroResp.usage?.input_tokens || 0,
      output_tokens: anthroResp.usage?.output_tokens || 0,
      total_tokens: (anthroResp.usage?.input_tokens || 0) + (anthroResp.usage?.output_tokens || 0)
    }
  };

  if (anthroResp.content) {
    const msgId = genId('msg-');
    const textParts = [];
    const toolParts = [];

    for (const block of anthroResp.content) {
      if (block.type === 'text') {
        textParts.push({ type: 'output_text', text: block.text, annotations: [] });
      } else if (block.type === 'tool_use') {
        toolParts.push({
          type: 'function_call',
          call_id: block.id,
          name: block.name,
          arguments: JSON.stringify(block.input),
          output: null
        });
      }
    }

    const msgContent = textParts.length > 0 ? textParts : [];
    if (msgContent.length > 0) {
      openaiResp.output.push({
        type: 'message',
        id: msgId,
        status: 'completed',
        role: 'assistant',
        content: msgContent
      });
    }

    // Add function calls as separate output items
    for (const tc of toolParts) {
      openaiResp.output.push(tc);
    }
  }

  return openaiResp;
}

// ─── SSE Streaming Converter ──────────────────────────────────────────────
// State machine for converting Anthropic SSE stream → OpenAI Responses SSE stream

class SSEStreamConverter {
  constructor(res, model) {
    this.res = res;
    this.model = model;
    this.buffer = '';
    this.currentText = '';
    this.inputTokens = 0;
    this.outputTokens = 0;
    this.msgId = genId('msg-');
    this.respId = genId('resp-');
    this.startedOutput = false;
    this.textMessageClosed = false;  // Track if the text message item has been closed
    this.currentEventType = '';  // Track the Anthropic SSE event type
    this.currentToolUse = null;  // Track in-progress tool_use block
    this.toolUseBlocks = [];     // Completed tool_use blocks
    this.outputIndex = 0;       // Track output item index
    this.ended = false;
  }

  // Feed a chunk of data from upstream
  feed(chunk) {
    this.buffer += chunk.toString();
    const lines = this.buffer.split('\n');
    this.buffer = lines.pop() || '';

    for (const line of lines) {
      this._processLine(line);
    }
  }

  _processLine(line) {
    // SSE format: "event: <type>" or "data: <json>" or empty line
    if (line.startsWith('event: ')) {
      this.currentEventType = line.slice(7).trim();
      return;
    }

    if (!line.startsWith('data: ')) return;

    const data = line.slice(6).trim();
    if (data === '[DONE]') {
      this._emitCompleted();
      return;
    }

    let event;
    try {
      event = JSON.parse(data);
    } catch (e) {
      return; // Skip unparseable data
    }

    // Dispatch by event type
    switch (event.type || this.currentEventType) {
      case 'message_start':
        this._onMessageStart(event);
        break;
      case 'content_block_start':
        this._onContentBlockStart(event);
        break;
      case 'content_block_delta':
        this._onContentBlockDelta(event);
        break;
      case 'content_block_stop':
        this._onContentBlockStop(event);
        break;
      case 'message_delta':
        this._onMessageDelta(event);
        break;
      case 'message_stop':
        this._onMessageStop(event);
        break;
      case 'error':
        // Upstream (v3 watchdog) sent an error SSE event on graceful shutdown
        this._onUpstreamError(event);
        break;
      case 'ping':
        // Forward ping as-is
        writeSSE(this.res, 'ping', { type: 'ping' });
        break;
      default:
        // Unknown event type, skip
        break;
    }
  }

  _onMessageStart(event) {
    this.inputTokens = event.message?.usage?.input_tokens || 0;
    this.model = event.message?.model || this.model;

    // Emit response.created
    writeSSE(this.res, 'response.created', {
      type: 'response.created',
      response: {
        id: this.respId,
        object: 'response',
        created_at: Math.floor(Date.now() / 1000),
        model: this.model,
        status: 'in_progress',
        output: [],
        usage: { input_tokens: this.inputTokens, output_tokens: 0, total_tokens: this.inputTokens }
      }
    });
  }

  _onContentBlockStart(event) {
    const block = event.content_block;

    if (block?.type === 'text') {
      // Start a new message output item
      writeSSE(this.res, 'response.output_item.added', {
        type: 'response.output_item.added',
        output_index: this.outputIndex,
        item: { type: 'message', id: this.msgId, status: 'in_progress', role: 'assistant', content: [] }
      });

      // Add content part
      writeSSE(this.res, 'response.content_part.added', {
        type: 'response.content_part.added',
        output_index: this.outputIndex,
        content_index: 0,
        part: { type: 'output_text', text: '', annotations: [] }
      });

      this.startedOutput = true;

    } else if (block?.type === 'tool_use') {
      // Close the text message item if it was started and not already closed
      if (this.startedOutput && this.currentText && !this.textMessageClosed) {
        this._closeTextMessage();
      }

      // Start a function_call output item
      this.currentToolUse = {
        id: block.id || genId('toolu_'),
        name: block.name,
        arguments: ''
      };

      writeSSE(this.res, 'response.output_item.added', {
        type: 'response.output_item.added',
        output_index: this.outputIndex,
        item: {
          type: 'function_call',
          call_id: this.currentToolUse.id,
          name: this.currentToolUse.name,
          arguments: '',
          output: null
        }
      });
    }
  }

  _onContentBlockDelta(event) {
    const delta = event.delta;

    if (delta?.type === 'text_delta') {
      const text = delta.text || '';
      this.currentText += text;
      writeSSE(this.res, 'response.output_text.delta', {
        type: 'response.output_text.delta',
        output_index: 0,
        content_index: 0,
        delta: text
      });

    } else if (delta?.type === 'input_json_delta') {
      // Tool use input streaming
      const partialJson = delta.partial_json || '';
      if (this.currentToolUse) {
        this.currentToolUse.arguments += partialJson;
      }
      writeSSE(this.res, 'response.function_call_arguments.delta', {
        type: 'response.function_call_arguments.delta',
        output_index: this.outputIndex,
        delta: partialJson
      });
    }
  }

  _onContentBlockStop(event) {
    if (this.currentToolUse) {
      // Complete the function_call output item
      writeSSE(this.res, 'response.function_call_arguments.done', {
        type: 'response.function_call_arguments.done',
        output_index: this.outputIndex,
        arguments: this.currentToolUse.arguments
      });
      writeSSE(this.res, 'response.output_item.done', {
        type: 'response.output_item.done',
        output_index: this.outputIndex,
        item: {
          type: 'function_call',
          call_id: this.currentToolUse.id,
          name: this.currentToolUse.name,
          arguments: this.currentToolUse.arguments,
          output: null
        }
      });

      this.toolUseBlocks.push(this.currentToolUse);
      this.currentToolUse = null;
      this.outputIndex++;
    }
  }

  _onMessageDelta(event) {
    this.outputTokens = event.usage?.output_tokens || this.outputTokens;
  }

  _closeTextMessage() {
    if (this.textMessageClosed) return;
    this.textMessageClosed = true;

    writeSSE(this.res, 'response.output_text.done', {
      type: 'response.output_text.done',
      output_index: 0,
      content_index: 0,
      text: this.currentText
    });
    writeSSE(this.res, 'response.content_part.done', {
      type: 'response.content_part.done',
      output_index: 0,
      content_index: 0,
      part: { type: 'output_text', text: this.currentText, annotations: [] }
    });
    writeSSE(this.res, 'response.output_item.done', {
      type: 'response.output_item.done',
      output_index: 0,
      item: {
        type: 'message',
        id: this.msgId,
        status: 'completed',
        role: 'assistant',
        content: [{ type: 'output_text', text: this.currentText, annotations: [] }]
      }
    });
  }

  _onMessageStop(event) {
    // Close the text message item if still open and not already closed
    if (this.startedOutput && this.currentText && !this.textMessageClosed) {
      this._closeTextMessage();
    }

    this._emitCompleted();
  }

  _onUpstreamError(event) {
    // v3 watchdog sent error SSE on graceful stream shutdown
    // Emit response.failed so Codex knows the stream was interrupted
    if (this.ended) return;
    this.ended = true;
    const errMsg = event?.error?.message || 'upstream stream error';
    log('CONVERTER_ERROR', 'upstream error event: ' + errMsg);
    writeSSE(this.res, 'response.failed', {
      type: 'response.failed',
      response: {
        id: this.respId,
        object: 'response',
        created_at: Math.floor(Date.now() / 1000),
        model: this.model,
        status: 'failed',
        error: { code: 'upstream_error', message: errMsg },
        output: [],
        usage: { input_tokens: this.inputTokens, output_tokens: this.outputTokens, total_tokens: this.inputTokens + this.outputTokens }
      }
    });
    if (!this.res.writableEnded) { this.res.end(); }
  }

  _emitCompleted() {
    if (this.ended) return;
    this.ended = true;
    // Clear heartbeat if exists
    if (this._heartbeat) { clearInterval(this._heartbeat); this._heartbeat = null; }

    // Build the complete output array for the completed event
    const output = [];

    if (this.currentText) {
      output.push({
        type: 'message',
        id: this.msgId,
        status: 'completed',
        role: 'assistant',
        content: [{ type: 'output_text', text: this.currentText, annotations: [] }]
      });
    }

    for (const tool of this.toolUseBlocks) {
      output.push({
        type: 'function_call',
        call_id: tool.id,
        name: tool.name,
        arguments: tool.arguments,
        output: null
      });
    }

    writeSSE(this.res, 'response.completed', {
      type: 'response.completed',
      response: {
        id: this.respId,
        object: 'response',
        created_at: Math.floor(Date.now() / 1000),
        model: this.model,
        status: 'completed',
        output: output,
        usage: {
          input_tokens: this.inputTokens,
          output_tokens: this.outputTokens,
          total_tokens: this.inputTokens + this.outputTokens
        }
      }
    });

    if (!this.res.writableEnded) {
      this.res.end();
    }
  }

  // Call when upstream ends
  finish() {
    if (this.ended) return;
    // If we haven't gotten a proper completion, emit one now
    this._emitCompleted();
  }
}


// ─── Chat Completions → Anthropic Messages conversion ─────────────────────
// Hermes agent uses OpenAI chat_completions mode; convert to Anthropic Messages
function convertChatToAnthropic(chatReq) {
  const messagesReq = {
    model: chatReq.model,
    max_tokens: chatReq.max_tokens || 4096,
    stream: chatReq.stream || false,
    messages: []
  };

  // Convert messages
  if (Array.isArray(chatReq.messages)) {
    for (const msg of chatReq.messages) {
      if (msg.role === 'system') {
        messagesReq.system = typeof msg.content === 'string' ? msg.content : JSON.stringify(msg.content);
      } else if (msg.role === 'user' || msg.role === 'assistant') {
        let content;
        if (typeof msg.content === 'string') {
          content = msg.content;
        } else if (Array.isArray(msg.content)) {
          content = msg.content.map(c => {
            if (c.type === 'text') return { type: 'text', text: c.text };
            if (c.type === 'image_url' && c.image_url) {
              const url = typeof c.image_url === 'string' ? c.image_url : c.image_url.url;
              if (url && url.startsWith('data:')) {
                const m = url.match(/^data:([^;]+);base64,(.+)$/);
                if (m) return { type: 'image', source: { type: 'base64', media_type: m[1], data: m[2] } };
              }
            }
            return c;
          });
        } else {
          content = msg.content;
        }
        messagesReq.messages.push({ role: msg.role, content });
      } else if (msg.role === 'tool') {
        // tool result → user message with tool_result
        messagesReq.messages.push({
          role: 'user',
          content: [{ type: 'tool_result', tool_use_id: msg.tool_call_id, content: msg.content }]
        });
      }
    }
  }

  // Convert tools (OpenAI function format → Anthropic)
  if (chatReq.tools && chatReq.tools.length > 0) {
    messagesReq.tools = chatReq.tools
      .filter(t => t.type === 'function' || t.function)
      .map(t => {
        const fn = t.function || t;
        return {
          name: fn.name,
          description: fn.description || '',
          input_schema: fn.parameters || { type: 'object', properties: {} }
        };
      })
      .filter(t => t.name);
    if (messagesReq.tools.length === 0) delete messagesReq.tools;
  }

  // Convert temperature
  if (chatReq.temperature !== undefined) messagesReq.temperature = chatReq.temperature;
  if (chatReq.top_p !== undefined) messagesReq.top_p = chatReq.top_p;

  return messagesReq;
}

// ─── Anthropic → Chat Completions response conversion ─────────────────────
function convertAnthropicToChat(anthroResp, model) {
  let content = '';
  const toolCalls = [];

  if (Array.isArray(anthroResp.content)) {
    for (const block of anthroResp.content) {
      if (block.type === 'text') {
        content += block.text;
      } else if (block.type === 'tool_use') {
        toolCalls.push({
          id: block.id,
          type: 'function',
          function: {
            name: block.name,
            arguments: JSON.stringify(block.input || {})
          }
        });
      }
    }
  }

  const message = { role: 'assistant', content };
  if (toolCalls.length > 0) message.tool_calls = toolCalls;

  return {
    id: anthroResp.id || 'chatcmpl-' + Math.random().toString(36).slice(2),
    object: 'chat.completion',
    created: Math.floor(Date.now() / 1000),
    model: model || anthroResp.model || 'unknown',
    choices: [{
      index: 0,
      message,
      finish_reason: anthroResp.stop_reason === 'tool_use' ? 'tool_calls' : 'stop'
    }],
    usage: {
      prompt_tokens: anthroResp.usage?.input_tokens || 0,
      completion_tokens: anthroResp.usage?.output_tokens || 0,
      total_tokens: (anthroResp.usage?.input_tokens || 0) + (anthroResp.usage?.output_tokens || 0)
    }
  };
}

// ─── SSE: Anthropic → Chat Completions streaming ──────────────────────────
class ChatSSEConverter {
  constructor(res, model) {
    this.res = res;
    this.model = model;
    this.buffer = '';
    this.sentRole = false;
    this.currentTool = null;
  }

  send(obj) {
    if (this.res.writableEnded) return;
    this.res.write('data: ' + JSON.stringify(obj) + '\n\n');
  }

  feed(chunk) {
    this.buffer += chunk.toString();
    const lines = this.buffer.split('\n');
    this.buffer = lines.pop() || '';

    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      const data = line.slice(6).trim();
      if (!data || data === '[DONE]') continue;
      try {
        const evt = JSON.parse(data);
        this.handleEvent(evt);
      } catch (e) {}
    }
  }

  handleEvent(evt) {
    if (evt.type === 'message_start' && evt.message) {
      if (!this.sentRole) {
        this.send({
          id: evt.message.id || 'chatcmpl-' + Math.random().toString(36).slice(2),
          object: 'chat.completion.chunk',
          created: Math.floor(Date.now() / 1000),
          model: this.model,
          choices: [{ index: 0, delta: { role: 'assistant', content: '' }, finish_reason: null }]
        });
        this.sentRole = true;
      }
    } else if (evt.type === 'content_block_start' && evt.content_block?.type === 'tool_use') {
      this.currentTool = { id: evt.content_block.id, name: evt.content_block.name, args: '' };
      this.send({
        id: 'chatcmpl-stream',
        object: 'chat.completion.chunk',
        created: Math.floor(Date.now() / 1000),
        model: this.model,
        choices: [{
          index: 0,
          delta: {
            tool_calls: [{
              index: 0,
              id: evt.content_block.id,
              type: 'function',
              function: { name: evt.content_block.name, arguments: '' }
            }]
          },
          finish_reason: null
        }]
      });
    } else if (evt.type === 'content_block_delta') {
      if (evt.delta?.text) {
        this.send({
          id: 'chatcmpl-stream',
          object: 'chat.completion.chunk',
          created: Math.floor(Date.now() / 1000),
          model: this.model,
          choices: [{ index: 0, delta: { content: evt.delta.text }, finish_reason: null }]
        });
      } else if (evt.delta?.partial_json && this.currentTool) {
        this.currentTool.args += evt.delta.partial_json;
        this.send({
          id: 'chatcmpl-stream',
          object: 'chat.completion.chunk',
          created: Math.floor(Date.now() / 1000),
          model: this.model,
          choices: [{
            index: 0,
            delta: {
              tool_calls: [{
                index: 0,
                function: { arguments: evt.delta.partial_json }
              }]
            },
            finish_reason: null
          }]
        });
      }
    } else if (evt.type === 'content_block_stop' && this.currentTool) {
      this.currentTool = null;
    } else if (evt.type === 'message_delta' && evt.delta) {
      if (evt.delta.stop_reason) {
        this.send({
          id: 'chatcmpl-stream',
          object: 'chat.completion.chunk',
          created: Math.floor(Date.now() / 1000),
          model: this.model,
          choices: [{ index: 0, delta: {}, finish_reason: evt.delta.stop_reason === 'tool_use' ? 'tool_calls' : 'stop' }]
        });
      }
    } else if (evt.type === 'message_stop') {
      this.send('[DONE]');
    }
  }

  send(data) {
    if (this.res.writableEnded) return;
    if (data === '[DONE]') {
      this.res.write('data: [DONE]\n\n');
    } else {
      this.res.write('data: ' + JSON.stringify(data) + '\n\n');
    }
  }

  finish() {
    if (this.res.writableEnded) return;
    this.res.write('data: [DONE]\n\n');
    this.res.end();
  }
}

// ─── Main HTTP Server ──────────────────────────────────────────────────────

const server = http.createServer((req, res) => {
  let body = '';
  req.on('data', chunk => { body += chunk; });
  req.on('end', () => {
    // Determine if this is a Responses API request
    const isResponsesAPI = req.url.startsWith('/v1/responses');
    const isChatCompletions = req.url.startsWith('/v1/chat/completions');
    let upstreamPath = req.url;
    let upstreamBody = body;
    let parsedReq = null;

    if (isResponsesAPI && body) {
      try {
        parsedReq = JSON.parse(body);
        // Override model with upstream model if not specified or if using a CC Switch model name
        if (!parsedReq.model || parsedReq.model === 'glm-5.2') {
          parsedReq.model = UPSTREAM_MODEL;
        }
        const messagesReq = convertRequestToAnthropic(parsedReq);
        upstreamPath = UPSTREAM_PATH_PREFIX + req.url.replace('/v1/responses', '/v1/messages');
        upstreamBody = JSON.stringify(messagesReq);
        log((parsedReq.stream ? 'STREAM' : 'NON-STREAM') + ' ' + req.method + ' ' + req.url + ' -> ' + UPSTREAM_HOST + ':' + UPSTREAM_PORT + upstreamPath + ' (model: ' + parsedReq.model + ')');
      } catch (e) {
        console.error('Parse error:', e.message);
      }
    } else if (isChatCompletions && body) {
      try {
        parsedReq = JSON.parse(body);
        if (!parsedReq.model || parsedReq.model === 'glm-5.2') {
          parsedReq.model = UPSTREAM_MODEL;
        }
        const messagesReq = convertChatToAnthropic(parsedReq);
        upstreamPath = UPSTREAM_PATH_PREFIX + '/v1/messages';
        upstreamBody = JSON.stringify(messagesReq);
        log((parsedReq.stream ? 'STREAM' : 'NON-STREAM') + ' ' + req.method + ' ' + req.url + ' -> ' + UPSTREAM_HOST + ':' + UPSTREAM_PORT + upstreamPath + ' (model: ' + parsedReq.model + ')');
      } catch (e) {
        console.error('Chat completions parse error:', e.message);
      }
    } else {
      log(req.method + ' ' + req.url + ' (passthrough)');
    }

    // Build upstream request options (HTTPS to 讯飞一号)
    const options = {
      hostname: UPSTREAM_HOST,
      port: UPSTREAM_PORT,
      path: upstreamPath,
      method: req.method,
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(upstreamBody),
        'anthropic-version': '2023-06-01',
      }
    };

    // Use upstream API key (ignore client's auth header)
    options.headers['x-api-key'] = UPSTREAM_API_KEY;

    const proxyReq = (USE_HTTPS ? https : http).request(options, (proxyRes) => {
      const contentType = proxyRes.headers['content-type'] || '';
      const isStream = parsedReq?.stream === true && contentType.includes('text/event-stream');

      if ((isResponsesAPI || isChatCompletions) && isStream && proxyRes.statusCode === 200) {
        // ─── Streaming mode: convert Anthropic SSE → OpenAI Responses SSE ───
        res.writeHead(200, {
          'Content-Type': 'text/event-stream',
          'Cache-Control': 'no-cache',
          'Connection': 'keep-alive',
          'X-Accel-Buffering': 'no'
        });

        // Heartbeat: send SSE comment every 15s to keep Codex Desktop from idle-disconnecting
        const heartbeat = setInterval(() => {
          if (res.writableEnded) { clearInterval(heartbeat); return; }
          try { res.write(': heartbeat\n\n'); } catch(e) { clearInterval(heartbeat); }
        }, 15000);

        const converter = isChatCompletions
          ? new ChatSSEConverter(res, parsedReq?.model)
          : new SSEStreamConverter(res, parsedReq?.model);
        converter._heartbeat = heartbeat;

        proxyRes.on('data', (chunk) => {
          converter.feed(chunk);
        });

        proxyRes.on('end', () => {
          converter.finish();
        });

        proxyRes.on('error', (e) => {
          log('PROXY_STREAM_ERR', e.message);
          // converter.finish() emits response.completed if not already ended
          // Safe to call even if res is partially written
          try { converter.finish(); } catch(err) { log('CONVERTER_FINISH_ERR', err.message); }
        });

      } else if ((isResponsesAPI || isChatCompletions) && proxyRes.statusCode === 200 && contentType.includes('application/json')) {
        // ─── Non-streaming mode: convert full response ───
        let respBody = '';
        proxyRes.on('data', chunk => { respBody += chunk; });
        proxyRes.on('end', () => {
          if (respBody) {
            try {
              const anthroResp = JSON.parse(respBody);
              const openaiResp = isChatCompletions
                ? convertAnthropicToChat(anthroResp, parsedReq?.model)
                : convertAnthropicToOpenAI(anthroResp, parsedReq?.model);
              res.writeHead(200, { 'Content-Type': 'application/json' });
              res.end(JSON.stringify(openaiResp));
              return;
            } catch (e) {
              console.error('Non-stream conversion error:', e.message);
            }
          }
          // Fall through: pass through as-is
          res.writeHead(proxyRes.statusCode, proxyRes.headers);
          res.end(respBody);
        });

      } else {
        // ─── Passthrough: error responses or non-Responses API ───
        // For error responses from upstream that are in Anthropic format but we need OpenAI format
        if ((isResponsesAPI || isChatCompletions) && proxyRes.statusCode !== 200) {
          let respBody = '';
          proxyRes.on('data', chunk => { respBody += chunk; });
          proxyRes.on('end', () => {
            try {
              const errResp = JSON.parse(respBody);
              res.writeHead(proxyRes.statusCode, { 'Content-Type': 'application/json' });
              res.end(JSON.stringify({
                error: {
                  message: errResp.error?.message || errResp.message || 'Upstream error',
                  type: errResp.error?.type || 'upstream_error',
                  code: proxyRes.statusCode
                }
              }));
            } catch (e) {
              res.writeHead(proxyRes.statusCode, proxyRes.headers);
              res.end(respBody);
            }
          });
        } else {
          // True passthrough
          res.writeHead(proxyRes.statusCode, proxyRes.headers);
          proxyRes.pipe(res);
        }
      }
    });

    proxyReq.on('error', (e) => {
      log('Proxy error: ' + e.message);
      res.writeHead(502, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: { message: 'Upstream proxy error: ' + e.message } }));
    });

    // 连接超时: v3抢占重连讯飞时经常需30-60秒,ccswitch必须等得起(默认300秒=5分钟,匹配v3的420秒总超时)
    // 仅当v3本身真挂了才会触发(本地连接不会卡,卡的是v3在等讯飞)
    const UPSTREAM_TIMEOUT_MS = parseInt(process.env.UPSTREAM_TIMEOUT_MS || '120000');
    proxyReq.setTimeout(UPSTREAM_TIMEOUT_MS, () => {
      log('Upstream timeout (v3 watchdog ' + (UPSTREAM_TIMEOUT_MS/1000) + 's) - v3可能挂了或讯飞长时间断线');
      proxyReq.destroy(new Error('upstream_timeout'));
    });

    if (upstreamBody) {
      proxyReq.write(upstreamBody);
    }
    proxyReq.end();
  });
});

server.listen(LISTEN_PORT, '0.0.0.0', () => {
  log('Codex Adapter Proxy: 127.0.0.1:' + LISTEN_PORT + ' -> http://' + UPSTREAM_HOST + ':' + UPSTREAM_PORT + UPSTREAM_PATH_PREFIX + ' (via v3 watchdog)');
  log('Converting: /v1/responses + /v1/chat/completions (OpenAI) -> /v1/messages (Anthropic), model: ' + UPSTREAM_MODEL + ', log: ' + LOG_FILE);
  log('Supports: non-streaming + SSE streaming with tool_use');
});
