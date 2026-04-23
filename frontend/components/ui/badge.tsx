import * as React from "react";

import { cn } from "@/lib/utils";

export type BadgeProps = React.HTMLAttributes<HTMLDivElement>;

function Badge({ className, ...props }: BadgeProps) {
  return (
    <div
      className={cn(
        "inline-flex items-center rounded-[3px] border border-borderSoft bg-bgSurface px-2 py-1 font-body text-[11px] font-semibold tracking-[0.05em] text-accentDeep",
        className
      )}
      {...props}
    />
  );
}

export { Badge };
