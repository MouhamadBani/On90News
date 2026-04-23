import * as React from "react";

import { cn } from "@/lib/utils";

export type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement>;

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={cn(
        "inline-flex items-center justify-center whitespace-nowrap rounded-[2px] border border-accentDeep bg-accentDeep px-4 py-2 font-display text-[16px] font-bold tracking-[0.02em] text-white transition-colors duration-150 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-accentPrimary disabled:cursor-not-allowed disabled:opacity-50",
        className
      )}
      {...props}
    />
  )
);

Button.displayName = "Button";

export { Button };
