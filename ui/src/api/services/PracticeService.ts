/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AdaptiveChallengeGenerateRequest } from '../models/AdaptiveChallengeGenerateRequest';
import type { ChallengeGenerateRequest } from '../models/ChallengeGenerateRequest';
import type { ChallengeGenerateResponse } from '../models/ChallengeGenerateResponse';
import type { ChallengeSubmitRequest } from '../models/ChallengeSubmitRequest';
import type { ChallengeSubmitResponse } from '../models/ChallengeSubmitResponse';
import type { PracticeRequest } from '../models/PracticeRequest';
import type { SentenceAnalyzeRequest } from '../models/SentenceAnalyzeRequest';
import type { StoryMessageRequest } from '../models/StoryMessageRequest';
import type { StoryMessageResponse } from '../models/StoryMessageResponse';
import type { StoryStartRequest } from '../models/StoryStartRequest';
import type { StoryStartResponse } from '../models/StoryStartResponse';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class PracticeService {
    /**
     * Leaderboard
     * @returns any Successful Response
     * @throws ApiError
     */
    public static leaderboardApiLeaderboardGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/leaderboard',
        });
    }
    /**
     * Practice
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static practiceApiPracticePost(
        requestBody: PracticeRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/practice',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Challenge Generate
     * @param requestBody
     * @returns ChallengeGenerateResponse Successful Response
     * @throws ApiError
     */
    public static challengeGenerateApiChallengeGeneratePost(
        requestBody: ChallengeGenerateRequest,
    ): CancelablePromise<ChallengeGenerateResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/challenge/generate',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Challenge Generate Adaptive
     * @param requestBody
     * @returns ChallengeGenerateResponse Successful Response
     * @throws ApiError
     */
    public static challengeGenerateAdaptiveApiChallengeGenerateAdaptivePost(
        requestBody: AdaptiveChallengeGenerateRequest,
    ): CancelablePromise<ChallengeGenerateResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/challenge/generate-adaptive',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Challenge Submit
     * @param requestBody
     * @returns ChallengeSubmitResponse Successful Response
     * @throws ApiError
     */
    public static challengeSubmitApiChallengeSubmitPost(
        requestBody: ChallengeSubmitRequest,
    ): CancelablePromise<ChallengeSubmitResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/challenge/submit',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Story Start
     * @param requestBody
     * @returns StoryStartResponse Successful Response
     * @throws ApiError
     */
    public static storyStartApiStoryStartPost(
        requestBody: StoryStartRequest,
    ): CancelablePromise<StoryStartResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/story/start',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Story Message
     * @param requestBody
     * @returns StoryMessageResponse Successful Response
     * @throws ApiError
     */
    public static storyMessageApiStoryMessagePost(
        requestBody: StoryMessageRequest,
    ): CancelablePromise<StoryMessageResponse> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/story/message',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Sentence Analyzer
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static sentenceAnalyzerApiSentenceAnalyzerPost(
        requestBody: SentenceAnalyzeRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/sentence-analyzer',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
