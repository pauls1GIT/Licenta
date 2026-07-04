/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { LearnRequest } from '../models/LearnRequest';
import type { LessonAnswerRequest } from '../models/LessonAnswerRequest';
import type { LessonRetryRequest } from '../models/LessonRetryRequest';
import type { LessonStartRequest } from '../models/LessonStartRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class LearningService {
    /**
     * Progress Me
     * @returns any Successful Response
     * @throws ApiError
     */
    public static progressMeApiProgressMeGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/progress/me',
        });
    }
    /**
     * Analytics Me
     * @returns any Successful Response
     * @throws ApiError
     */
    public static analyticsMeApiAnalyticsMeGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/analytics/me',
        });
    }
    /**
     * Analytics Me Advanced
     * @returns any Successful Response
     * @throws ApiError
     */
    public static analyticsMeAdvancedApiAnalyticsMeAdvancedGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/analytics/me/advanced',
        });
    }
    /**
     * Recommendation Next
     * @returns any Successful Response
     * @throws ApiError
     */
    public static recommendationNextApiRecommendationNextGet(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/recommendation/next',
        });
    }
    /**
     * Learn
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static learnApiLearnPost(
        requestBody: LearnRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learn',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Learn Get
     * @param lessonId
     * @returns any Successful Response
     * @throws ApiError
     */
    public static learnGetApiLearnLessonIdGet(
        lessonId: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/learn/{lesson_id}',
            path: {
                'lesson_id': lessonId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Learn Start
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static learnStartApiLearnStartPost(
        requestBody: LessonStartRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learn/start',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Learn Answer
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static learnAnswerApiLearnAnswerPost(
        requestBody: LessonAnswerRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learn/answer',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Learn Retry
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static learnRetryApiLearnRetryPost(
        requestBody: LessonRetryRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/learn/retry',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Learn Attempt Get
     * @param attemptId
     * @returns any Successful Response
     * @throws ApiError
     */
    public static learnAttemptGetApiLearnAttemptAttemptIdGet(
        attemptId: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/learn/attempt/{attempt_id}',
            path: {
                'attempt_id': attemptId,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
