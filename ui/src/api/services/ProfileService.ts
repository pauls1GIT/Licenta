/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DailyGoalRequest } from '../models/DailyGoalRequest';
import type { FriendRequestCreate } from '../models/FriendRequestCreate';
import type { FriendRequestRespond } from '../models/FriendRequestRespond';
import type { ProfileResponse } from '../models/ProfileResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ProfileService {
    /**
     * Profile Me
     * @returns ProfileResponse Successful Response
     * @throws ApiError
     */
    public static profileMeApiProfileMeGet(): CancelablePromise<ProfileResponse> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/profile/me',
        });
    }
    /**
     * Incoming Friend Requests
     * @returns any Successful Response
     * @throws ApiError
     */
    public static incomingFriendRequestsApiProfileMeFriendsRequestsGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/profile/me/friends/requests',
        });
    }
    /**
     * Send Friend Request
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static sendFriendRequestApiProfileMeFriendsRequestPost(
        requestBody: FriendRequestCreate,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/profile/me/friends/request',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Respond Friend Request
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static respondFriendRequestApiProfileMeFriendsRespondPost(
        requestBody: FriendRequestRespond,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/profile/me/friends/respond',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Xp Logs
     * @returns any Successful Response
     * @throws ApiError
     */
    public static xpLogsApiProfileMeXpLogsGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/profile/me/xp-logs',
        });
    }
    /**
     * Goal
     * @returns any Successful Response
     * @throws ApiError
     */
    public static goalApiGoalGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/goal',
        });
    }
    /**
     * Update Goal
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static updateGoalApiGoalPut(
        requestBody: DailyGoalRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'PUT',
            url: '/api/goal',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Recover Streak
     * @returns any Successful Response
     * @throws ApiError
     */
    public static recoverStreakApiStreakRecoverPost(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/streak/recover',
        });
    }
}
