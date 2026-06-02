import { useEffect, useState } from "react";
import { CheckCircle2, CreditCard, Download, Loader2, ReceiptText } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  absoluteApiUrl,
  fetchMyFees,
  initiateFeePayment,
  openRealtimeSocket,
  verifyFeePayment,
  type FeeRecord,
} from "@/lib/api";

const statusClass: Record<FeeRecord["status"], string> = {
  Paid: "bg-emerald-600 text-white",
  Pending: "bg-amber-500 text-white",
  Partial: "bg-sky-600 text-white",
  Overdue: "bg-red-600 text-white",
};

export default function ParentFees() {
  const [fees, setFees] = useState<FeeRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [payingId, setPayingId] = useState<number | null>(null);
  const [successId, setSuccessId] = useState<number | null>(null);
  const [error, setError] = useState("");

  const loadFees = () => {
    setLoading(true);
    fetchMyFees()
      .then(setFees)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load fees"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadFees();
  }, []);

  useEffect(() => {
    const socket = openRealtimeSocket<{ fee?: FeeRecord }>(["fee_status"], (message) => {
      if (message.event === "fee.status_updated" && message.payload?.fee) {
        setFees((current) => current.map((fee) => (fee.id === message.payload.fee?.id ? message.payload.fee : fee)));
        setSuccessId(message.payload.fee.id);
      }
    });
    return () => socket?.close();
  }, []);

  const payNow = async (fee: FeeRecord) => {
    setError("");
    setPayingId(fee.id);
    try {
      const checkout = await initiateFeePayment(fee.id, fee.balanceAmount || fee.amount);
      const result = await verifyFeePayment(checkout.transaction.id, checkout.gatewayCheckout.demoPaymentId);
      setFees((current) => current.map((item) => (item.id === result.fee.id ? result.fee : item)));
      setSuccessId(result.fee.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment failed");
    } finally {
      setPayingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Fee Payment</h1>
        <p className="text-sm text-muted-foreground mt-1">Live fee status, invoices, receipts, and payment history</p>
      </div>

      {error && <div className="rounded-md bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</div>}

      {successId && (
        <div className="flex items-center gap-3 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          <CheckCircle2 className="h-5 w-5" />
          Payment verified. Dashboards and reports are refreshing live.
        </div>
      )}

      <div className="space-y-3">
        {loading ? (
          <Card>
            <CardContent className="flex h-28 items-center justify-center gap-2 p-5 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading fee records
            </CardContent>
          </Card>
        ) : (
          fees.map((fee) => (
            <Card key={fee.id} className={successId === fee.id ? "border-emerald-500/40" : undefined}>
              <CardContent className="grid gap-4 p-5 lg:grid-cols-[1fr_auto] lg:items-center">
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-medium text-foreground">{fee.month} Fee</h3>
                    <Badge className={statusClass[fee.status]}>{fee.status}</Badge>
                  </div>
                  <div className="grid gap-2 text-sm text-muted-foreground sm:grid-cols-3">
                    <span>Amount: ₹{fee.amount.toLocaleString()}</span>
                    <span>Paid: ₹{fee.paidAmount.toLocaleString()}</span>
                    <span>Balance: ₹{fee.balanceAmount.toLocaleString()}</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {fee.transactions.slice(0, 3).map((transaction) => (
                      <span key={transaction.id} className="inline-flex items-center gap-1 rounded-md bg-muted px-2 py-1 text-xs text-muted-foreground">
                        <ReceiptText className="h-3 w-3" />
                        {transaction.status} - ₹{transaction.amount.toLocaleString()}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 lg:justify-end">
                  <Button asChild variant="outline" size="sm">
                    <a href={absoluteApiUrl(fee.invoiceUrl)} target="_blank" rel="noreferrer">
                      <Download className="mr-2 h-4 w-4" />
                      Invoice
                    </a>
                  </Button>
                  {fee.transactions.find((transaction) => transaction.receiptUrl) && (
                    <Button asChild variant="outline" size="sm">
                      <a href={absoluteApiUrl(fee.transactions.find((transaction) => transaction.receiptUrl)?.receiptUrl || "")} target="_blank" rel="noreferrer">
                        <ReceiptText className="mr-2 h-4 w-4" />
                        Receipt
                      </a>
                    </Button>
                  )}
                  {fee.status !== "Paid" && (
                    <Button size="sm" onClick={() => payNow(fee)} disabled={payingId === fee.id}>
                      {payingId === fee.id ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <CreditCard className="mr-2 h-4 w-4" />}
                      Pay Now
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
