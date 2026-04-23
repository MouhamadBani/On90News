type EmptyStateProps = {
  message: string;
  title?: string;
};

export default function EmptyState({ message, title = "No Results Yet" }: EmptyStateProps) {
  return (
    <div className="rounded-3xl bg-white/70 p-10 text-center shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)]">
      <h2 className="font-display text-2xl font-semibold text-slate-900">{title}</h2>
      <p className="mx-auto mt-3 max-w-2xl text-sm leading-7 text-slate-600">{message}</p>
    </div>
  );
}
