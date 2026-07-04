/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { LearnAnswer } from './LearnAnswer';
export type LearnRequest = {
    language?: (string | null);
    category?: (string | null);
    scenario?: (string | null);
    difficulty?: (string | null);
    lesson_id?: (string | null);
    answers?: (Array<LearnAnswer> | null);
};

