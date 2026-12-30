export interface ApiErrorShape {
  status: number;
  code: string;
  message: string;
  retryAfterSec?: number;
}

export class ApiError extends Error implements ApiErrorShape {
  status: number;
  code: string;
  retryAfterSec?: number;

  constructor(
    status: number,
    code: string,
    message: string,
    retryAfterSec?: number,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.retryAfterSec = retryAfterSec;
  }
}

export type AsyncStatus = "idle" | "loading" | "success" | "error";

export interface PageResult<T> {
  items: T[];
  total: number;
  offset: number;
  limit: number;
}
