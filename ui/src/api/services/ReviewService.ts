/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ReviewSubmitRequest } from '../models/ReviewSubmitRequest';
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class ReviewService {
    /**
     * Review Due
     * @param language
     * @returns any Successful Response
     * @throws ApiError
     */
    public static reviewDueApiReviewDueGet(
        language?: (string | null),
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/api/review/due',
            query: {
                'language': language,
            },
            errors: {
                422: `Validation Error`,
            },
        });
    }
    /**
     * Review Submit
     * @param requestBody
     * @returns any Successful Response
     * @throws ApiError
     */
    public static reviewSubmitApiReviewSubmitPost(
        requestBody: ReviewSubmitRequest,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'POST',
            url: '/api/review/submit',
            body: requestBody,
            mediaType: 'application/json',
            errors: {
                422: `Validation Error`,
            },
        });
    }
}
