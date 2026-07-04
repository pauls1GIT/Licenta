/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ProfileResponse = {
    id: number;
    username: string;
    total_xp: number;
    friends: Array<string>;
    current_streak: number;
    streak_freezes: number;
    used_freezes: number;
    recoveries_used: number;
    level: number;
    xp_into_level: number;
    xp_for_next_level: number;
    xp_breakdown: Array<Record<string, any>>;
};

