/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SpeakingRealtimeEndRequest } from '../models/SpeakingRealtimeEndRequest';
import type { SpeakingRealtimeStartRequest } from '../models/SpeakingRealtimeStartRequest';
import type { SpeakingTurnLogRequest } from '../models/SpeakingTurnLogRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class SpeakingService {
    /**
     * Speaking Realtime Start
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static speakingRealtimeStartApiSpeakingRealtimeStartPost(
        requestBody: SpeakingRealtimeStartRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/speaking/realtime/start',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Speaking Realtime Sdp
     * @param sessionId
     * @param voice
     * @returns any Successful Response
     * @throws ApiError
     */
    public static speakingRealtimeSdpApiSpeakingRealtimeSdpSessionIdPost(
        sessionId: string,
        voice: string = 'marin',
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/speaking/realtime/sdp/{session_id}',
            path: {
                'session_id': sessionId,
            },
            query: {
                'voice': voice,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Speaking Realtime Turn
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static speakingRealtimeTurnApiSpeakingRealtimeTurnPost(
        requestBody: SpeakingTurnLogRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/speaking/realtime/turn',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Speaking Realtime Get
     * @param sessionId
     * @returns any Successful Response
     * @throws ApiError
     */
    public static speakingRealtimeGetApiSpeakingRealtimeSessionSessionIdGet(
        sessionId: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/speaking/realtime/session/{session_id}',
            path: {
                'session_id': sessionId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Speaking Realtime End
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static speakingRealtimeEndApiSpeakingRealtimeEndPost(
        requestBody: SpeakingRealtimeEndRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/speaking/realtime/end',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
