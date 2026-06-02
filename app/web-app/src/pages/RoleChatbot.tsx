import { FormEvent, useState } from "react";
import { MessageCircle, Send } from "lucide-react";
import { chatWithAssistant, chatWithNlp } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

type ChatMessage = {
  id: number;
  sender: "user" | "assistant";
  text: string;
  meta?: string;
};

export default function RoleChatbot() {
  const user = useAuthStore((state) => state.user);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 1,
      sender: "assistant",
      text: "How can I help in your portal today?",
      meta: "Role-aware ERP Assistant",
    },
  ]);
  const [message, setMessage] = useState("");
  const [suggestions, setSuggestions] = useState<string[]>([
    "Summarize my dashboard",
    "What should I check next?",
    "Help me with today's work",
  ]);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    await sendMessage(message);
  }

  async function sendMessage(rawMessage: string) {
    const trimmed = rawMessage.trim();
    if (!trimmed || loading) return;

    const userMessage: ChatMessage = {
      id: Date.now(),
      sender: "user",
      text: trimmed,
    };
    setMessages((current) => [...current, userMessage]);
    setMessage("");
    setLoading(true);

    try {
      const schoolId = typeof user?.school_id === "number" ? user.school_id : undefined;
      const response = await chatWithAssistant({
        message: trimmed,
        schoolId,
      });
      setSuggestions(response.suggestions);
      setMessages((current) => [
        ...current,
        {
          id: Date.now() + 1,
          sender: "assistant",
          text: response.reply,
          meta: `${response.role} - ${response.intent}${response.safety?.blocked ? " - blocked" : ""}`,
        },
      ]);
    } catch (assistantError) {
      try {
        const response = await chatWithNlp({
          message: trimmed,
          schoolId: typeof user?.school_id === "number" ? user.school_id : undefined,
        });
        setSuggestions(response.suggestions);
        setMessages((current) => [
          ...current,
          {
            id: Date.now() + 1,
            sender: "assistant",
            text: response.reply,
            meta: `${response.routedTo} - ${response.intent} - ${Math.round(response.confidence * 100)}%`,
          },
        ]);
      } catch (nlpError) {
        const message = nlpError instanceof Error
          ? nlpError.message
          : assistantError instanceof Error
            ? assistantError.message
            : "Unable to process this request.";
        setMessages((current) => [
          ...current,
          {
            id: Date.now() + 1,
            sender: "assistant",
            text: message,
            meta: "Error",
          },
        ]);
      }
    } finally {
      setLoading(false);
    }
  }

  function handleSuggestionClick(nextMessage: string) {
    setMessage(nextMessage);
    void sendMessage(nextMessage);
  }

  const roleLabel = user?.role ? user.role.replace(/_/g, " ") : "Current role";

  return (
    <div className="h-[calc(100vh-9rem)] min-h-[560px] flex flex-col bg-card rounded-xl shadow-card overflow-hidden">
      <div className="h-16 px-5 border-b border-border flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-9 h-9 rounded-lg bg-primary/10 flex items-center justify-center shrink-0">
            <MessageCircle className="w-5 h-5 text-primary" />
          </div>
          <div className="min-w-0">
            <h1 className="text-base font-semibold text-foreground">ERP Chatbot</h1>
            <p className="text-xs text-muted-foreground truncate">Role-aware assistance</p>
          </div>
        </div>
        <span className="h-9 inline-flex items-center rounded-lg border border-border bg-background px-3 text-xs font-medium text-muted-foreground whitespace-nowrap">
          {roleLabel}
        </span>
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-4">
        {messages.map((item) => (
          <div key={item.id} className={`flex ${item.sender === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[78%] rounded-xl px-4 py-3 ${
                item.sender === "user"
                  ? "bg-primary text-primary-foreground"
                  : "bg-background border border-border text-foreground"
              }`}
            >
              <p className="text-sm leading-relaxed whitespace-pre-line">{item.text}</p>
              {item.meta && (
                <p className={`text-[11px] mt-2 ${item.sender === "user" ? "text-primary-foreground/75" : "text-muted-foreground"}`}>
                  {item.meta}
                </p>
              )}
            </div>
          </div>
        ))}
      </div>

      {suggestions.length > 0 && (
        <div className="px-4 pb-3 flex gap-2 overflow-x-auto">
          {suggestions.slice(0, 4).map((item) => (
            <button
              key={item}
              type="button"
              onClick={() => handleSuggestionClick(item)}
              disabled={loading}
              className="shrink-0 rounded-lg border border-border bg-background px-3 py-2 text-xs text-muted-foreground hover:text-foreground hover:bg-surface-hover disabled:opacity-50"
            >
              {item}
            </button>
          ))}
        </div>
      )}

      <form onSubmit={handleSubmit} className="p-4 border-t border-border flex items-center gap-3">
        <input
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Type a request"
          className="flex-1 h-11 rounded-lg border border-border bg-background px-4 text-sm text-foreground outline-none focus:ring-2 focus:ring-primary/20"
        />
        <button
          type="submit"
          disabled={loading || !message.trim()}
          className="h-11 w-11 rounded-lg bg-primary text-primary-foreground flex items-center justify-center disabled:opacity-50"
          title="Send"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}
