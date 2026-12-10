from botocore.exceptions import ClientError


class S3Storage:
    def __init__(self, client, bucket_name: str):
        self.client = client
        self.bucket_name = bucket_name

    async def upload(self, key: str, data: bytes, content_type: str) -> None:
        await self.client.put_object(
            Bucket=self.bucket_name, Key=key, Body=data, ContentType=content_type
        )

    async def generate_presigned_url(self, key: str) -> str:
        url = await self.client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": key,
            },
            ExpiresIn=300,
        )

        return url

    async def exists(self, key: str) -> bool:
        try:
            await self.client.head_object(
                Bucket=self.bucket_name,
                Key=key,
            )
        except ClientError as exc:
            status_code = exc.response["ResponseMetadata"]["HTTPStatusCode"]
            if status_code == 404:
                return False
            raise
        return True

    async def delete(self, key: str) -> None:
        await self.client.delete_object(
            Bucket=self.bucket_name,
            Key=key,
        )

    async def delete_bulk(self, keys: list[str]):
        if keys:
            await self.client.delete_objects(
                Bucket=self.bucket_name,
                Delete={"Objects": [{"Key": key} for key in keys], "Quiet": True},
            )
